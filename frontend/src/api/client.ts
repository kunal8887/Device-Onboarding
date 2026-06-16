import axios from 'axios';

const apiClient = axios.create({
  baseURL: '/api',
  headers: {
    'Accept': 'application/json',
  },
  timeout: 60000,
});

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const message = error.response?.data?.detail || error.message || 'An unexpected error occurred';
    console.error('[API Error]', message);
    return Promise.reject(error);
  }
);

export default apiClient;
