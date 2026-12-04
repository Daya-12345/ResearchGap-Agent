import axios, { AxiosError } from 'axios';
import { env } from '../config/env';

export class ApiError extends Error {
  status?: number;
  detail?: string;

  constructor(message: string, status?: number, detail?: string) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
    Object.setPrototypeOf(this, ApiError.prototype);
  }
}

export const apiClient = axios.create({
  baseURL: env.apiBaseUrl,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 1800000, // 30 mins timeout for large context local LLM operations
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<{ detail?: string | Array<{ msg: string }> }>) => {
    if (axios.isCancel(error) || error.name === 'CanceledError' || error.code === 'ERR_CANCELED') {
      throw new ApiError('Request was cancelled by user.', 0, 'Cancelled');
    }
    if (error.response) {
      const status = error.response.status;
      const data = error.response.data;

      let detailMessage = 'An error occurred on the server.';
      if (typeof data?.detail === 'string') {
        detailMessage = data.detail;
      } else if (Array.isArray(data?.detail)) {
        detailMessage = data.detail.map((err) => err.msg).join('; ');
      }

      throw new ApiError(detailMessage, status, detailMessage);
    } else if (
      error.code === 'ECONNABORTED' ||
      error.message?.toLowerCase().includes('timeout')
    ) {
      throw new ApiError(
        'The operation timed out while waiting for the LLM response. Local Ollama analysis may take longer for multi-paper tasks. Please try analyzing papers individually or retry.',
        0,
        'Request Timeout'
      );
    } else if (error.request) {
      throw new ApiError(
        'Unable to connect to the backend server. Please verify the API server is running.',
        0
      );
    } else {
      throw new ApiError(error.message || 'An unexpected error occurred.');
    }
  }
);
