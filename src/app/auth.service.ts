import { HttpClient } from '@angular/common/http';
import { inject, Injectable, signal } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, finalize, map, Observable, of, shareReplay, tap, throwError } from 'rxjs';

import {
  ACCESS_TOKEN_STORAGE_KEY,
  API_BASE_URL,
  REFRESH_TOKEN_STORAGE_KEY,
  USER_STORAGE_KEY
} from './core/app.constants';
import { AuthChallenge, AuthResponse, LoginCredentials, ProfileUpdate, RegisterPayload, UserProfile } from './core/api.models';
import { decodeDemoJwt, isTokenExpired } from './core/jwt.util';

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly http = inject(HttpClient);
  private readonly router = inject(Router);

  private readonly accessTokenState = signal<string | null>(localStorage.getItem(ACCESS_TOKEN_STORAGE_KEY));
  private readonly refreshTokenState = signal<string | null>(
    localStorage.getItem(REFRESH_TOKEN_STORAGE_KEY)
  );
  private readonly userState = signal<UserProfile | null>(this.readStoredUser());
  private refreshRequest?: Observable<string>;

  readonly user = this.userState.asReadonly();

  constructor() {
    this.restoreSession();
  }

  accessToken(): string | null {
    return this.accessTokenState();
  }

  isAuthenticated(): boolean {
    return !isTokenExpired(this.accessTokenState()) || !isTokenExpired(this.refreshTokenState());
  }

  hasValidRefreshToken(): boolean {
    return !isTokenExpired(this.refreshTokenState());
  }

  login(credentials: LoginCredentials, language: string): Observable<AuthChallenge> {
    return this.http.post<AuthChallenge>(`${API_BASE_URL}/auth/login`, { ...credentials, language });
  }

  register(payload: RegisterPayload, language: string): Observable<AuthChallenge> {
    return this.http.post<AuthChallenge>(`${API_BASE_URL}/auth/register`, { ...payload, language });
  }

  verifyCode(challengeId: string, code: string): Observable<UserProfile> {
    return this.http.post<AuthResponse>(`${API_BASE_URL}/auth/verify-code`, { challengeId, code }).pipe(
      tap((response) => this.persistSession(response)),
      map((response) => response.user)
    );
  }

  resendCode(challengeId: string, language: string): Observable<AuthChallenge> {
    return this.http.post<AuthChallenge>(`${API_BASE_URL}/auth/resend-code`, { challengeId, language });
  }

  refreshAccessToken(): Observable<string> {
    if (this.refreshRequest) return this.refreshRequest;
    const refresh = this.refreshTokenState();
    if (!refresh || isTokenExpired(refresh)) {
      this.expireSession();
      return throwError(() => new Error('Refresh token expired'));
    }
    this.refreshRequest = this.http.post<{ access: string; refresh?: string }>(
      `${API_BASE_URL}/auth/refresh`, { refresh }
    ).pipe(
      map((response) => {
        this.accessTokenState.set(response.access);
        localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, response.access);
        if (response.refresh) {
          this.refreshTokenState.set(response.refresh);
          localStorage.setItem(REFRESH_TOKEN_STORAGE_KEY, response.refresh);
        }
        return response.access;
      }),
      catchError((error) => {
        if (error.status === 400 || error.status === 401) this.expireSession();
        return throwError(() => error);
      }),
      finalize(() => { this.refreshRequest = undefined; }),
      shareReplay(1)
    );
    return this.refreshRequest;
  }

  loadProfile(): Observable<UserProfile> {
    return this.http.get<UserProfile>(`${API_BASE_URL}/auth/me`).pipe(
      tap((user) => this.setUser(user))
    );
  }

  updateProfile(payload: ProfileUpdate): Observable<UserProfile> {
    return this.http.patch<UserProfile>(`${API_BASE_URL}/auth/me`, payload).pipe(
      tap((user) => this.setUser(user))
    );
  }

  uploadAvatar(file: File): Observable<UserProfile> {
    const body = new FormData();
    body.append('avatar', file);
    return this.http.post<UserProfile>(`${API_BASE_URL}/auth/avatar`, body).pipe(
      tap((user) => this.setUser(user))
    );
  }

  removeAvatar(): Observable<UserProfile> {
    return this.http.delete<UserProfile>(`${API_BASE_URL}/auth/avatar`).pipe(
      tap((user) => this.setUser(user))
    );
  }

  logout(redirectToLogin = true): Observable<void> {
    return this.http.post<void>(`${API_BASE_URL}/auth/logout`, { refresh: this.refreshTokenState() ?? '' }).pipe(
      catchError(() => of(void 0)),
      tap(() => {
        this.clearSession();

        if (redirectToLogin) {
          void this.router.navigate(['/login']);
        }
      })
    );
  }

  private restoreSession(): void {
    const token = this.accessTokenState();

    if (isTokenExpired(token) && isTokenExpired(this.refreshTokenState())) {
      this.clearSession();
      return;
    }

    if (!this.userState()) {
      const payload = decodeDemoJwt(token);
      if (payload && typeof payload.name === 'string' && typeof payload.email === 'string' && (payload.role === 'traveler' || payload.role === 'manager')) {
        this.userState.set({
          id: Number(payload.sub),
          name: payload.name,
          email: payload.email,
          role: payload.role
        });
      }
    }
  }

  private persistSession(response: AuthResponse): void {
    this.accessTokenState.set(response.access);
    this.refreshTokenState.set(response.refresh);
    this.setUser(response.user);

    localStorage.setItem(ACCESS_TOKEN_STORAGE_KEY, response.access);
    localStorage.setItem(REFRESH_TOKEN_STORAGE_KEY, response.refresh);
  }

  private setUser(user: UserProfile): void {
    this.userState.set(user);
    localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  }

  private expireSession(): void {
    this.clearSession();
    if (this.router.url.startsWith('/profile')) {
      void this.router.navigate(['/login'], { queryParams: { redirectTo: '/profile' } });
    }
  }

  private clearSession(): void {
    this.accessTokenState.set(null);
    this.refreshTokenState.set(null);
    this.userState.set(null);

    localStorage.removeItem(ACCESS_TOKEN_STORAGE_KEY);
    localStorage.removeItem(REFRESH_TOKEN_STORAGE_KEY);
    localStorage.removeItem(USER_STORAGE_KEY);
  }

  private readStoredUser(): UserProfile | null {
    const rawUser = localStorage.getItem(USER_STORAGE_KEY);
    if (!rawUser) {
      return null;
    }

    try {
      return JSON.parse(rawUser) as UserProfile;
    } catch {
      return null;
    }
  }
}
