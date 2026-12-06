import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, OnDestroy, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';

import { AuthService } from '../auth.service';
import { getErrorKey, getErrorMessage } from '../core/api-error.util';
import { SupportConversation, SupportMessage } from '../core/api.models';
import { I18nService } from '../i18n.service';
import { ToursService } from '../tours.service';

@Component({
  selector: 'app-contacts',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './contacts.component.html',
  styleUrl: './contacts.component.css'
})
export class ContactsComponent implements OnInit, OnDestroy {
  readonly i18n = inject(I18nService);
  readonly auth = inject(AuthService);
  private readonly toursService = inject(ToursService);

  readonly conversations = signal<SupportConversation[]>([]);
  readonly selectedConversationId = signal<number | null>(null);
  readonly selectedConversation = computed(() =>
    this.conversations().find((item) => item.id === this.selectedConversationId()) ?? null
  );
  readonly messages = signal<SupportMessage[]>([]);
  readonly loading = signal(false);
  readonly loadingMessages = signal(false);
  readonly sending = signal(false);
  readonly errorKey = signal('');
  readonly errorText = signal('');
  readonly error = computed(() =>
    this.errorKey() ? this.i18n.t(this.errorKey()) : this.errorText()
  );
  readonly isSupportAgent = computed(() => {
    const role = this.auth.user()?.role;
    return role === 'manager' || role === 'admin';
  });

  question = '';
  reply = '';
  private refreshTimer?: number;

  ngOnInit(): void {
    if (!this.auth.isAuthenticated()) return;
    this.refreshConversations();
    this.refreshTimer = window.setInterval(() => {
      if (document.visibilityState === 'visible') this.refreshConversations();
    }, 5000);
  }

  ngOnDestroy(): void {
    if (this.refreshTimer !== undefined) window.clearInterval(this.refreshTimer);
  }

  selectConversation(conversation: SupportConversation): void {
    this.selectedConversationId.set(conversation.id);
    this.loadMessages(conversation.id);
  }

  createConversation(): void {
    const question = this.question.trim();
    this.errorKey.set('');
    this.errorText.set('');
    if (!question) {
      this.errorKey.set('support.errors.questionRequired');
      return;
    }
    if (question.length > 200) {
      this.errorKey.set('support.errors.questionLength');
      return;
    }

    this.sending.set(true);
    this.toursService.createSupportConversation(question).subscribe({
      next: (conversation) => {
        this.question = '';
        this.conversations.update((items) => [conversation, ...items]);
        this.selectedConversationId.set(conversation.id);
        this.messages.set(conversation.lastMessage ? [conversation.lastMessage] : []);
        this.sending.set(false);
      },
      error: (error) => {
        this.showError(error);
        this.sending.set(false);
      }
    });
  }

  sendMessage(): void {
    const conversationId = this.selectedConversationId();
    const text = this.reply.trim();
    if (!conversationId || !text) return;
    if (text.length > 1000) {
      this.errorKey.set('support.errors.messageLength');
      return;
    }

    this.errorKey.set('');
    this.errorText.set('');
    this.sending.set(true);
    this.toursService.sendSupportMessage(conversationId, text).subscribe({
      next: (message) => {
        this.reply = '';
        this.messages.update((items) => [...items, message]);
        this.sending.set(false);
        this.refreshConversations();
      },
      error: (error) => {
        this.showError(error);
        this.sending.set(false);
      }
    });
  }

  private refreshConversations(): void {
    this.loading.set(this.conversations().length === 0);
    this.toursService.getSupportConversations().subscribe({
      next: (items) => {
        this.conversations.set(items);
        let selectedId = this.selectedConversationId();
        if (!selectedId || !items.some((item) => item.id === selectedId)) {
          selectedId = items[0]?.id ?? null;
          this.selectedConversationId.set(selectedId);
        }
        this.loading.set(false);
        if (selectedId) this.loadMessages(selectedId);
      },
      error: (error) => {
        this.showError(error);
        this.loading.set(false);
      }
    });
  }

  private loadMessages(conversationId: number): void {
    this.loadingMessages.set(this.messages().length === 0);
    this.toursService.getSupportMessages(conversationId).subscribe({
      next: (messages) => {
        if (this.selectedConversationId() === conversationId) this.messages.set(messages);
        this.loadingMessages.set(false);
      },
      error: (error) => {
        this.showError(error);
        this.loadingMessages.set(false);
      }
    });
  }

  private showError(error: unknown): void {
    if (error instanceof HttpErrorResponse && error.status >= 500) {
      this.errorText.set('');
      this.errorKey.set('support.errors.server');
      return;
    }
    const key = getErrorKey(error);
    if (key) {
      this.errorKey.set(key);
      this.errorText.set('');
    } else {
      this.errorKey.set('');
      this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
    }
  }
}
