import { HttpErrorResponse } from '@angular/common/http';

export function getErrorKey(error: unknown): string {
  if (error instanceof HttpErrorResponse) {
    const rawMessageKey = error.error?.messageKey;
    const messageKey = typeof rawMessageKey === 'string'
      ? rawMessageKey
      : Array.isArray(rawMessageKey) && typeof rawMessageKey[0] === 'string'
        ? rawMessageKey[0]
        : '';
    if (messageKey) {
      return messageKey;
    }

    if (error.status === 0) {
      return 'errors.network';
    }

    if (error.status === 401) {
      return 'errors.sessionExpired';
    }

    if (error.status === 403) {
      return 'errors.forbidden';
    }

    if (error.status === 404) {
      return 'errors.notFound';
    }
  }

  return 'errors.generic';
}

export function getErrorMessage(error: unknown, fallback: string): string {
  if (error instanceof HttpErrorResponse) {
    if (error.error && typeof error.error === 'object') {
      const entries = Object.entries(error.error as Record<string, unknown>);
      for (const [, value] of entries) {
        if (typeof value === 'string' && value.trim()) {
          return value;
        }

        if (Array.isArray(value) && value.length && typeof value[0] === 'string') {
          return value[0];
        }
      }
    }

    const serverMessage =
      typeof error.error?.message === 'string'
        ? error.error.message
        : typeof error.error?.detail === 'string'
          ? error.error.detail
          : '';

    if (serverMessage) {
      return serverMessage;
    }
  }

  return fallback;
}
