import { CommonModule } from '@angular/common';
import { Component, computed, inject, OnDestroy, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';

import { AuthService } from '../auth.service';
import { getErrorKey, getErrorMessage } from '../core/api-error.util';
import { AuthChallenge } from '../core/api.models';
import { I18nService } from '../i18n.service';

@Component({
  selector: 'app-login',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './login.component.html',
  styleUrl: './login.component.css'
})
export class LoginComponent implements OnDestroy {
  readonly i18n = inject(I18nService);
  private readonly auth = inject(AuthService);
  private readonly router = inject(Router);
  private readonly route = inject(ActivatedRoute);

  readonly loading = signal(false);
  readonly errorKey = signal('');
  readonly errorText = signal('');
  readonly error = computed(() =>
    this.errorKey() ? this.i18n.t(this.errorKey()) : this.errorText()
  );
  readonly mode = signal<'login' | 'register'>('login');
  readonly phase = signal<'credentials' | 'code'>('credentials');
  readonly challenge = signal<AuthChallenge | null>(null);
  readonly resendSeconds = signal(0);
  readonly noticeKey = signal('');
  private countdownId?: number;

  name = '';
  email = '';
  password = '';
  confirmPassword = '';
  code = '';

  ngOnDestroy(): void {
    if (this.countdownId !== undefined) window.clearInterval(this.countdownId);
  }

  toggleMode(nextMode: 'login' | 'register'): void {
    this.mode.set(nextMode);
    this.errorKey.set('');
    this.errorText.set('');
    this.noticeKey.set('');
    this.phase.set('credentials');
    this.challenge.set(null);
    this.code = '';
  }

  submit(): void {
    if (this.phase() === 'code') {
      this.verifyCode();
      return;
    }
    this.loading.set(true);
    this.errorKey.set('');
    this.errorText.set('');

    if (this.mode() === 'register') {
      if (this.password !== this.confirmPassword) {
        this.errorKey.set('login.passwordMismatch');
        this.loading.set(false);
        return;
      }

      this.auth.register({ name: this.name.trim(), email: this.email, password: this.password }, this.i18n.lang()).subscribe({
        next: (challenge) => {
          this.showChallenge(challenge);
          this.loading.set(false);
        },
        error: (error) => {
          const key = getErrorKey(error);
          if (key) {
            this.errorKey.set(key);
          } else {
            this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
          }
          this.loading.set(false);
        }
      });
      return;
    }

    this.auth.login({ email: this.email, password: this.password }, this.i18n.lang()).subscribe({
      next: (challenge) => {
        this.showChallenge(challenge);
        this.loading.set(false);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key) {
          this.errorKey.set(key);
        } else {
          this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        }
        this.loading.set(false);
      }
    });
  }

  verifyCode(): void {
    const challenge = this.challenge();
    if (!challenge || !/^\d{6}$/.test(this.code.trim())) {
      this.errorKey.set('auth.codeInvalid');
      return;
    }
    this.loading.set(true);
    this.errorKey.set('');
    this.auth.verifyCode(challenge.challengeId, this.code.trim()).subscribe({
      next: () => {
        const redirectTo = this.route.snapshot.queryParamMap.get('redirectTo') || '/profile';
        void this.router.navigateByUrl(redirectTo);
        this.loading.set(false);
      },
      error: (error) => {
        this.errorKey.set(getErrorKey(error));
        this.loading.set(false);
      }
    });
  }

  resendCode(): void {
    const challenge = this.challenge();
    if (!challenge || this.resendSeconds() > 0 || this.loading()) return;
    this.loading.set(true);
    this.errorKey.set('');
    this.auth.resendCode(challenge.challengeId, this.i18n.lang()).subscribe({
      next: (updated) => {
        this.showChallenge(updated);
        this.noticeKey.set('auth.codeResent');
        this.loading.set(false);
      },
      error: (error) => {
        this.errorKey.set(getErrorKey(error));
        this.loading.set(false);
      }
    });
  }

  backToCredentials(): void {
    this.phase.set('credentials');
    this.errorKey.set('');
    this.noticeKey.set('');
    this.code = '';
  }

  private showChallenge(challenge: AuthChallenge): void {
    this.challenge.set(challenge);
    this.phase.set('code');
    this.code = '';
    this.noticeKey.set('auth.codeSent');
    this.resendSeconds.set(challenge.resendAfterSeconds);
    if (this.countdownId !== undefined) window.clearInterval(this.countdownId);
    this.countdownId = window.setInterval(() => {
      this.resendSeconds.update((seconds) => Math.max(0, seconds - 1));
    }, 1000);
  }
}
