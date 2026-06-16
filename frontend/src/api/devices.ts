import apiClient from './client';

export interface Device {
  id: number;
  device_id: string;
  serial_number: string;
  mac_address: string;
  device_type: string;
  manufacturer: string | null;
  firmware_version: string | null;
  ip_address: string | null;
  location: string | null;
  purchase_date: string | null;
  created_at: string;
  updated_at?: string;
}

export async function listDevices(
  skip = 0,
  limit = 100,
  search?: string,
  deviceType?: string,
  manufacturer?: string
): Promise<Device[]> {
  const response = await apiClient.get<Device[]>('/devices', {
    params: {
      skip,
      limit,
      search: search || undefined,
      device_type: deviceType || undefined,
      manufacturer: manufacturer || undefined,
    },
  });
  return response.data;
}
