
const TOKEN_KEY = 'ttc_access_token';
const REFRESH_TOKEN_KEY = 'ttc_refresh_token';
const USER_KEY = 'ttc_user';

// Production API URL is configured through Vercel environment variables.
// The fallback ensures requests still use Render if the variable is missing.
export const API_BASE_URL = (
  import.meta.env.VITE_API_URL ||
  'https://school-mark-management.onrender.com/api/v1'
).replace(/\/+$/, '');

// ==============================
// AUTHENTICATION STORAGE
// ==============================

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): any | null {
  const userStr = localStorage.getItem(USER_KEY);

  if (!userStr || userStr === 'undefined') {
    return null;
  }

  try {
    return JSON.parse(userStr);
  } catch {
    return null;
  }
}

export function setAuthSession(
  token: string,
  refreshToken: string,
  user: any
) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

// ==============================
// API ERROR HANDLING
// ==============================

export class ApiError extends Error {
  status: number;
  details?: any;

  constructor(message: string, status: number, details?: any) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.details = details;
  }
}

// ==============================
// API REQUEST FUNCTION
// ==============================

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {

  const token = getStoredToken();

  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  };

  // Attach authentication token when available
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  // Build the correct API URL
  const url = endpoint.startsWith('http')
    ? endpoint
    : `${API_BASE_URL}${
        endpoint.startsWith('/') ? endpoint : `/${endpoint}`
      }`;

  // Log API requests for debugging
  console.log('[API REQUEST]:', url);

  let response: Response;

  try {
    response = await fetch(url, {
      ...options,
      headers,
    });
  } catch (error) {
    throw new ApiError(
      'Unable to connect to the server. Please check your internet connection.',
      0,
      error
    );
  }

  // Handle unauthorized requests
  if (response.status === 401) {
    clearAuthSession();

    window.dispatchEvent(new Event('auth:unauthorized'));

    const errData = await response.json().catch(() => ({}));

    throw new ApiError(
      errData.detail || 'Session expired or unauthorized',
      401,
      errData
    );
  }

  // Handle other HTTP errors
  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));

    const msg = Array.isArray(errData.detail)
      ? errData.detail
          .map((e: any) => e.msg || JSON.stringify(e))
          .join(', ')
      : errData.detail || `Request failed with status ${response.status}`;

    throw new ApiError(msg, response.status, errData);
  }

  // Handle empty responses (e.g. HTTP 204)
  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}
