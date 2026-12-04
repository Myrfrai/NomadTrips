import { HttpEvent, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { catchError, Observable, switchMap, throwError } from 'rxjs';

import { AuthService } from '../auth.service';
import { API_BASE_URL } from './app.constants';
import { isTokenExpired } from './jwt.util';

export const authInterceptor: HttpInterceptorFn = (req, next) => {
  const authService = inject(AuthService);
  const publicAuthRoutes = ['/auth/login', '/auth/register', '/auth/verify-code', '/auth/resend-code', '/auth/refresh', '/auth/logout'];
  if (publicAuthRoutes.some((route) => req.url === `${API_BASE_URL}${route}`)) {
    return next(req);
  }

  const withToken = (token: string) => req.clone({ setHeaders: { Authorization: `Bearer ${token}` } });
  const send = (token: string | null, allowRetry = true): Observable<HttpEvent<unknown>> => next(token ? withToken(token) : req).pipe(
    catchError((error) => {
      if (allowRetry && error.status === 401 && authService.hasValidRefreshToken()) {
        return authService.refreshAccessToken().pipe(switchMap((fresh) => send(fresh, false)));
      }
      return throwError(() => error);
    })
  );

  const token = authService.accessToken();
  if (authService.hasValidRefreshToken() && isTokenExpired(token, 30)) {
    return authService.refreshAccessToken().pipe(
      switchMap((fresh) => send(fresh, false))
    );
  }
  return send(token);
};
