import { CommonModule } from '@angular/common';
import { Component, computed, HostListener, inject, OnInit, signal } from '@angular/core';
import { RouterLink } from '@angular/router';

import { getErrorKey, getErrorMessage } from '../core/api-error.util';
import { Tour } from '../core/api.models';
import { I18nService } from '../i18n.service';
import { ToursService } from '../tours.service';

@Component({
  selector: 'app-popular',
  standalone: true,
  imports: [CommonModule, RouterLink],
  templateUrl: './popular.component.html',
  styleUrl: './popular.component.css'
})
export class PopularComponent implements OnInit {
  readonly i18n = inject(I18nService);
  private readonly toursService = inject(ToursService);
  private readonly pageSize = 3;

  readonly tours = signal<Tour[]>([]);
  readonly currentPage = signal(0);
  readonly pageCount = computed(() => Math.ceil(this.tours().length / this.pageSize));
  readonly pageIndexes = computed(() => Array.from({ length: this.pageCount() }, (_, index) => index));
  readonly visibleTours = computed(() => {
    const start = this.currentPage() * this.pageSize;
    return this.tours().slice(start, start + this.pageSize);
  });
  readonly loading = signal(false);
  readonly errorKey = signal('');
  readonly errorText = signal('');
  readonly error = computed(() =>
    this.errorKey() ? this.i18n.t(this.errorKey()) : this.errorText()
  );

  ngOnInit(): void {
    this.loadPopular();
  }

  loadPopular(forceRefresh = false): void {
    this.loading.set(this.tours().length === 0);
    this.errorKey.set('');
    this.errorText.set('');

    this.toursService.getPopularTours(forceRefresh).subscribe({
      next: (tours) => {
        this.tours.set(tours);
        this.currentPage.set(Math.min(this.currentPage(), Math.max(this.pageCount() - 1, 0)));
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

  selectPage(page: number): void {
    if (page >= 0 && page < this.pageCount()) this.currentPage.set(page);
  }

  previousPage(): void {
    const count = this.pageCount();
    if (count > 1) this.currentPage.update((page) => (page - 1 + count) % count);
  }

  nextPage(): void {
    const count = this.pageCount();
    if (count > 1) this.currentPage.update((page) => (page + 1) % count);
  }

  @HostListener('window:keydown', ['$event'])
  onCarouselKeydown(event: KeyboardEvent): void {
    if (this.pageCount() < 2 || event.altKey || event.ctrlKey || event.metaKey) return;

    const target = event.target;
    if (target instanceof HTMLElement && (
      target.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName)
    )) return;

    if (event.key === 'ArrowLeft') {
      event.preventDefault();
      this.previousPage();
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      this.nextPage();
    }
  }
}
