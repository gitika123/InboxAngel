import type { ThreadOut, MessageOut, AskOut } from '@/types';

// Use /api prefix for nginx proxy, or full URL for local development
const API_BASE = import.meta.env.VITE_API_BASE || '/api';

export function getUserEmail(): string {
  const params = new URLSearchParams(window.location.search);
  return params.get('user_email') || 'you@example.com';
}

export function setUserEmail(email: string): void {
  const url = new URL(window.location.href);
  url.searchParams.set('user_email', email);
  window.history.pushState({}, '', url.toString());
}

class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
    this.name = 'ApiError';
  }
}

async function fetchApi<T>(endpoint: string, options?: RequestInit): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options?.headers,
    },
  });

  if (!response.ok) {
    let errorMessage = `API error: ${response.status} ${response.statusText}`;
    try {
      const errorData = await response.json();
      errorMessage = errorData.detail || errorData.message || errorMessage;
    } catch {
      // Use default error message
    }
    throw new ApiError(response.status, errorMessage);
  }

  return response.json();
}

export async function listThreads({
  unread_only = false,
  limit = 50,
}: {
  unread_only?: boolean;
  limit?: number;
} = {}): Promise<ThreadOut[]> {
  const userEmail = getUserEmail();
  const params = new URLSearchParams({
    user_email: userEmail,
    unread_only: String(unread_only),
    limit: String(limit),
  });

  return fetchApi<ThreadOut[]>(`/threads?${params}`);
}

export async function listThreadMessages(
  threadId: string,
  limit = 100
): Promise<MessageOut[]> {
  const params = new URLSearchParams({ limit: String(limit) });
  return fetchApi<MessageOut[]>(`/threads/${threadId}/messages?${params}`);
}

export async function patchMessage(
  messageId: string,
  patch: Partial<{ is_read: boolean; is_starred: boolean }>
): Promise<MessageOut> {
  return fetchApi<MessageOut>(`/messages/${messageId}`, {
    method: 'PATCH',
    body: JSON.stringify(patch),
  });
}

export async function searchMessages(q: string, limit = 20): Promise<MessageOut[]> {
  const userEmail = getUserEmail();
  const params = new URLSearchParams({
    user_email: userEmail,
    q,
    limit: String(limit),
  });

  return fetchApi<MessageOut[]>(`/search?${params}`);
}

export async function ask(query: string): Promise<AskOut> {
  const userEmail = getUserEmail();
  return fetchApi<AskOut>('/ask', {
    method: 'POST',
    body: JSON.stringify({ user_email: userEmail, query }),
  });
}
