import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios';
import type { ApiError } from '@/types/api';

const TOKEN_KEY = 'access_token';

export const apiClient = axios.create({
  // ✅ Use env var. Falls back to '/api/v1' for local development (Vite proxy).
  // In production (Vercel), set VITE_API_URL="https://your-backend.onrender.com/v1"
  baseURL: import.meta.env.VITE_API_URL || '/api/v1',
});

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

// ---------- Auth header injection ----------

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getStoredToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  
  // Safety net: If we are sending FormData, ensure Axios knows to set the boundary
  if (config.data instanceof FormData) {
    delete config.headers['Content-Type']; 
  }
  
  return config;
});

// ---------- 401 handling ----------

type UnauthorizedHandler = () => void;
let onUnauthorized: UnauthorizedHandler | null = null;

export function setUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  onUnauthorized = handler;
}

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiError>) => {
    if (error.response?.status === 401) {
      setStoredToken(null);
      onUnauthorized?.();
    }
    return Promise.reject(error);
  },
);

// ---------- Error message extraction ----------

export function extractErrorMessage(err: any): string {
  if (!err) return 'Something went wrong';
  if (typeof err === 'string') return err;

  // 1. Check FastAPI Validation Errors (422)
  if (err.response?.data?.detail) {
    const detail = err.response.data.detail;
    if (Array.isArray(detail)) {
      return detail
        .map((d: any) => `${d.loc?.slice(-1)[0] || 'field'}: ${d.msg}`)
        .join(', ');
    }
    if (typeof detail === 'string') return detail;
  }

  // 2. Check if the backend sends a custom 'message' or 'error' field
  if (err.response?.data?.message) return err.response.data.message;
  if (err.response?.data?.error) return err.response.data.error;

  // 3. Fallback to specific Axios network errors
  if (err.code === 'ERR_NETWORK') {
    return 'Cannot connect to the server. Please check your internet connection.';
  }

   // 4. If it's a generic 401 from Axios, translate it
  if (err.response?.status === 401) {
    return 'Invalid email/phone or password.';
  }
  if (err.response?.status === 429) {
    return 'Too many attempts. Please wait a minute and try again.';
  }

  // 5. Final fallback
  if (err.message) return err.message;
  
  return 'An unexpected error occurred';
}