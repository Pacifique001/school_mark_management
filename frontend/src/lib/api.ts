const TOKEN_KEY = 'ttc_access_token';
const REFRESH_TOKEN_KEY = 'ttc_refresh_token';
const USER_KEY = 'ttc_user';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): any | null {
  const userStr = localStorage.getItem(USER_KEY);
  if (!userStr || userStr === 'undefined') return null;
  try {
    return JSON.parse(userStr);
  } catch {
    return null;
  }
}

export function setAuthSession(token: string, refreshToken: string, user: any) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuthSession() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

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

export async function apiRequest<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> || {}),
  };

  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const url = endpoint.startsWith('http') ? endpoint : `/api/v1${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    // If unauthorized, clear token and emit custom event
    clearAuthSession();
    window.dispatchEvent(new Event('auth:unauthorized'));
    const errData = await response.json().catch(() => ({}));
    throw new ApiError(errData.detail || 'Session expired or unauthorized', 401, errData);
  }

  if (!response.ok) {
    const errData = await response.json().catch(() => ({}));
    const msg = Array.isArray(errData.detail)
      ? errData.detail.map((e: any) => e.msg || JSON.stringify(e)).join(', ')
      : errData.detail || 'Request failed';
    throw new ApiError(msg, response.status, errData);
  }

  return response.json();
}
