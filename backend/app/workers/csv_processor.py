"""Celery task for asynchronous CSV processing.

This is the core processing engine of the application. It reads an uploaded
CSV file, validates each row, batch-inserts valid devices into MySQL,
records validation errors, publishes Kafka events, and streams progress
updates to the frontend via Redis pub/sub.
"""

import json
import math

import pandas as pd
import redis

from app.core.config import settings
from app.core.logging import get_logger
from app.db.session import SessionLocal
from app.events.kafka_producer import KafkaEventProducer
from app.models.device import Device
from app.models.import_error import ImportError as ImportErrorModel
from app.repositories.device_repository import DeviceRepository
from app.repositories.import_error_repository import ImportErrorRepository
from app.repositories.import_task_repository import ImportTaskRepository
from app.schemas.device import DeviceCreate
from app.services.csv_validator import CSVValidatorService
from app.utils.validators import validate_csv_headers
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


def publish_progress(task_id: str, progress_data: dict) -> None:
    """Publish progress update to Redis pub/sub for SSE consumption.

    Args:
        task_id: The import task UUID.
        progress_data: Dictionary containing status, counters, and progress info.
    """
    try:
        r = redis.from_url(settings.REDIS_URL)
        channel = f"import_progress:{task_id}"
        r.publish(channel, json.dumps(progress_data))
        r.close()
    except Exception as e:
        logger.error(f"Failed to publish progress to Redis: {e}")


@celery_app.task(name="app.workers.csv_processor.process_csv_task", bind=True, max_retries=0)
def process_csv_task(self, task_id: str, file_path: str) -> dict:
    """Process an uploaded CSV file asynchronously.

    Reads the CSV, validates each row, batch-inserts valid devices,
    records errors, publishes Kafka events, and updates progress
    throughout the process.

    Args:
        task_id: The import task UUID.
        file_path: Path to the saved CSV file on disk.

    Returns:
        Dictionary summarizing the processing results.
    """
    db = SessionLocal()
    task_repo = ImportTaskRepository(db)
    device_repo = DeviceRepository(db)
    error_repo = ImportErrorRepository(db)
    validator = CSVValidatorService()
    kafka_producer = KafkaEventProducer()

    processed = 0
    successful = 0
    failed = 0
    total = 0

    try:
        task_repo.update_status(task_id, "PROCESSING")
        publish_progress(task_id, {
            "status": "PROCESSING",
            "processed_records": 0,
            "successful_records": 0,
            "failed_records": 0,
            "total_records": 0,
        })

        logger.info(f"Starting CSV processing for task_id={task_id}, file={file_path}")

        try:
            df = pd.read_csv(file_path, dtype=str, keep_default_na=False)
        except Exception as e:
            error_msg = f"Failed to read CSV file: {str(e)}"
            logger.error(error_msg)
            task_repo.update_status(task_id, "FAILED")
            task_repo.set_error_summary(task_id, error_msg)
            publish_progress(task_id, {
                "status": "FAILED",
                "processed_records": 0,
                "successful_records": 0,
                "failed_records": 0,
                "total_records": 0,
                "error": error_msg,
            })
            return {"status": "FAILED", "error": error_msg}

        df.columns = [col.strip().lower() for col in df.columns]
        total = len(df)

        header_errors = validate_csv_headers(list(df.columns))
        if header_errors:
            error_msg = "; ".join(header_errors)
            logger.error(f"CSV header validation failed: {error_msg}")
            task_repo.update_progress(task_id, 0, 0, 0, total)
            task_repo.update_status(task_id, "FAILED")
            task_repo.set_error_summary(task_id, error_msg)
            publish_progress(task_id, {
                "status": "FAILED",
                "processed_records": 0,
                "successful_records": 0,
                "failed_records": 0,
                "total_records": total,
                "error": error_msg,
            })
            return {"status": "FAILED", "error": error_msg}

        task_repo.update_progress(task_id, 0, 0, 0, total)

        task = task_repo.get_by_task_id(task_id)
        if not task:
            raise ValueError(f"ImportTask not found: {task_id}")
        import_task_db_id = task.id

        valid_batch: list[dict] = []
        error_batch: list[dict] = []
        kafka_events: list[dict] = []
        seen_device_ids: set[str] = set()
        seen_serial_numbers: set[str] = set()
        batch_size = settings.BATCH_SIZE

        for idx, row in df.iterrows():
            row_number = int(idx) + 2  # +2 because: 0-indexed + header row
            row_dict = row.to_dict()

            cleaned = validator.clean_row(row_dict)
            errors = validator.validate_row(cleaned, row_number)

            device_id_val = cleaned.get("device_id")
            serial_val = cleaned.get("serial_number")

            if not errors and device_id_val:
                if device_id_val in seen_device_ids:
                    errors.append(f"Duplicate device_id '{device_id_val}' within this file")
                else:
                    seen_device_ids.add(device_id_val)

            if not errors and serial_val:
                if serial_val in seen_serial_numbers:
                    errors.append(f"Duplicate serial_number '{serial_val}' within this file")
                else:
                    seen_serial_numbers.add(serial_val)

            if errors:
                failed += 1
                for error_msg in errors:
                    error_batch.append({
                        "import_task_id": import_task_db_id,
                        "row_number": row_number,
                        "device_id": device_id_val if device_id_val else None,
                        "error_message": error_msg,
                    })
            else:
                valid_batch.append(cleaned)
                kafka_events.append({
                    "device_id": device_id_val,
                    "serial_number": serial_val,
                })

            processed += 1

            if len(valid_batch) >= batch_size:
                batch_successful = _flush_valid_batch(
                    db, device_repo, error_repo, valid_batch, kafka_events,
                    kafka_producer, task_id, import_task_db_id, seen_device_ids, seen_serial_numbers,
                )
                successful += batch_successful
                failed += (len(valid_batch) - batch_successful)
                valid_batch.clear()
                kafka_events.clear()

            if len(error_batch) >= batch_size:
                error_repo.batch_create(error_batch)
                db.commit()
                error_batch.clear()

            if processed % 50 == 0 or processed == total:
                task_repo.update_progress(task_id, processed, successful, failed, total)
                publish_progress(task_id, {
                    "status": "PROCESSING",
                    "processed_records": processed,
                    "successful_records": successful,
                    "failed_records": failed,
                    "total_records": total,
                })

        if valid_batch:
            batch_successful = _flush_valid_batch(
                db, device_repo, error_repo, valid_batch, kafka_events,
                kafka_producer, task_id, import_task_db_id, seen_device_ids, seen_serial_numbers,
            )
            successful += batch_successful
            failed += (len(valid_batch) - batch_successful)

        if error_batch:
            error_repo.batch_create(error_batch)
            db.commit()

        task_repo.update_progress(task_id, processed, successful, failed, total)

        final_status = "COMPLETED"
        summary = None
        if failed > 0:
            summary = f"{failed} of {total} records failed validation"
        if successful == 0 and total > 0:
            final_status = "FAILED"
            summary = f"All {total} records failed validation"

        task_repo.update_status(task_id, final_status)
        if summary:
            task_repo.set_error_summary(task_id, summary)

        publish_progress(task_id, {
            "status": final_status,
            "processed_records": processed,
            "successful_records": successful,
            "failed_records": failed,
            "total_records": total,
        })

        logger.info(
            f"CSV processing complete: task_id={task_id}, "
            f"total={total}, successful={successful}, failed={failed}"
        )

        return {
            "status": final_status,
            "total": total,
            "successful": successful,
            "failed": failed,
        }

    except Exception as e:
        logger.error(f"Critical error processing task_id={task_id}: {e}", exc_info=True)
        try:
            task_repo.update_status(task_id, "FAILED")
            task_repo.set_error_summary(task_id, f"Processing error: {str(e)}")
            task_repo.update_progress(task_id, processed, successful, failed, total)
            publish_progress(task_id, {
                "status": "FAILED",
                "processed_records": processed,
                "successful_records": successful,
                "failed_records": failed,
                "total_records": total,
                "error": str(e),
            })
        except Exception:
            logger.error("Failed to update task status after error", exc_info=True)
        return {"status": "FAILED", "error": str(e)}

    finally:
        kafka_producer.close()
        db.close()


def _flush_valid_batch(
    db,
    device_repo: DeviceRepository,
    error_repo: ImportErrorRepository,
    valid_batch: list[dict],
    kafka_events: list[dict],
    kafka_producer: KafkaEventProducer,
    task_id: str,
    import_task_db_id: int,
    seen_device_ids: set[str],
    seen_serial_numbers: set[str],
) -> int:
    """Flush a batch of valid devices to the database.

    Checks for database-level duplicates before insertion. Records that
    conflict with existing database entries are converted to errors.

    Args:
        db: SQLAlchemy session.
        device_repo: Device repository instance.
        error_repo: Import error repository instance.
        valid_batch: List of cleaned row dicts ready for insertion.
        kafka_events: List of device info dicts for Kafka publishing.
        kafka_producer: Kafka producer instance.
        task_id: Import task UUID.
        import_task_db_id: Database ID of the ImportTask.
        seen_device_ids: Set of device_ids seen in this file.
        seen_serial_numbers: Set of serial numbers seen in this file.

    Returns:
        Number of devices successfully inserted.
    """
    successful_count = 0
    batch_device_ids = [d["device_id"] for d in valid_batch if d.get("device_id")]
    batch_serials = [d["serial_number"] for d in valid_batch if d.get("serial_number")]

    existing_ids = device_repo.find_existing_device_ids(batch_device_ids)
    existing_serials = device_repo.find_existing_serial_numbers(batch_serials)

    devices_to_insert: list[DeviceCreate] = []
    events_to_publish: list[dict] = []

    for i, row_data in enumerate(valid_batch):
        device_id = row_data.get("device_id", "")
        serial = row_data.get("serial_number", "")
        row_errors = []

        if device_id in existing_ids:
            row_errors.append(f"device_id '{device_id}' already exists in database")

        if serial in existing_serials:
            row_errors.append(f"serial_number '{serial}' already exists in database")

        if row_errors:
            for error_msg in row_errors:
                error_repo.create(
                    import_task_id=import_task_db_id,
                    row_number=0,
                    device_id=device_id,
                    error_message=error_msg,
                )
        else:
            try:
                device_create = DeviceCreate(**row_data)
                devices_to_insert.append(device_create)
                events_to_publish.append(kafka_events[i] if i < len(kafka_events) else {
                    "device_id": device_id,
                    "serial_number": serial,
                })
            except Exception as e:
                error_repo.create(
                    import_task_id=import_task_db_id,
                    row_number=0,
                    device_id=device_id,
                    error_message=f"Data conversion error: {str(e)}",
                )

    if devices_to_insert:
        try:
            device_repo.batch_create(devices_to_insert)
            db.commit()
            successful_count = len(devices_to_insert)

            try:
                kafka_producer.publish_batch(task_id, events_to_publish)
            except Exception as e:
                logger.error(f"Kafka publish failed (non-fatal): {e}")

        except Exception as e:
            db.rollback()
            logger.error(f"Batch insert failed, falling back to individual inserts: {e}")
            for j, device_create in enumerate(devices_to_insert):
                try:
                    device_repo.create(device_create)
                    db.commit()
                    successful_count += 1
                    try:
                        if j < len(events_to_publish):
                            kafka_producer.publish_device_onboarded(
                                task_id,
                                events_to_publish[j]["device_id"],
                                events_to_publish[j]["serial_number"],
                            )
                    except Exception:
                        pass
                except Exception as insert_err:
                    db.rollback()
                    error_repo.create(
                        import_task_id=import_task_db_id,
                        row_number=0,
                        device_id=device_create.device_id,
                        error_message=f"Insert failed: {str(insert_err)}",
                    )
                    db.commit()
    else:
        db.commit()

    return successful_count
