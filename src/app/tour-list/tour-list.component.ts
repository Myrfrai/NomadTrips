import { CommonModule } from '@angular/common';
import { Component, computed, HostListener, inject, OnDestroy, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { finalize, Observable } from 'rxjs';

import { AuthService } from '../auth.service';
import { getErrorKey, getErrorMessage } from '../core/api-error.util';
import { Destination, SearchResponse, Tour, TourFilters } from '../core/api.models';
import { FavoritesService } from '../favorites.service';
import { I18nService } from '../i18n.service';
import { ToursService } from '../tours.service';

const defaultFilters = (): TourFilters => ({
  search: '',
  region: '',
  season: '',
  maxPrice: ''
});

@Component({
  selector: 'app-tour-list',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './tour-list.component.html',
  styleUrl: './tour-list.component.css'
})
export class TourListComponent implements OnInit, OnDestroy {
  readonly i18n = inject(I18nService);
  readonly auth = inject(AuthService);
  readonly favorites = inject(FavoritesService);
  private readonly router = inject(Router);
  private readonly toursService = inject(ToursService);
  private readonly pageSize = 3;
  private refreshTimer?: number;

  readonly tours = signal<Tour[]>([]);
  readonly destinations = signal<Destination[]>([]);
  readonly totalResults = computed(() => this.tours().length + this.destinations().length);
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
  readonly favoriteBusyId = signal<number | null>(null);

  filters = defaultFilters();

  ngOnInit(): void {
    this.favorites.load();
    this.loadTours();
    this.refreshTimer = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        this.loadTours(false, true);
      }
    }, 30_000);
  }

  toggleFavorite(tourId: number, event: Event): void {
    event.preventDefault();
    event.stopPropagation();
    if (!this.auth.isAuthenticated()) {
      void this.router.navigate(['/login'], { queryParams: { redirectTo: '/' } });
      return;
    }
    if (this.favoriteBusyId() === tourId) return;

    this.favoriteBusyId.set(tourId);
    const request = this.favorites.isFavorite(tourId)
      ? this.favorites.remove(tourId)
      : this.favorites.add(tourId);
    request.pipe(finalize(() => this.favoriteBusyId.set(null))).subscribe({ error: () => undefined });
  }

  ngOnDestroy(): void {
    if (this.refreshTimer !== undefined) {
      window.clearInterval(this.refreshTimer);
    }
  }

  applyFilters(): void {
    this.loadTours(true);
  }

  resetFilters(): void {
    this.filters = defaultFilters();
    this.loadTours(true);
  }

  selectPage(page: number): void {
    if (page >= 0 && page < this.pageCount()) {
      this.currentPage.set(page);
    }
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

  loadTours(resetPage = false, silent = false): void {
    if (resetPage) {
      this.currentPage.set(0);
    }
    this.loading.set(!silent);
    this.errorKey.set('');
    this.errorText.set('');

    const request: Observable<Tour[] | SearchResponse> = this.filters.search.trim()
      ? this.toursService.search(this.filters, this.i18n.lang())
      : this.toursService.getTours(this.filters, this.i18n.lang());
    request.subscribe({
      next: (result) => {
        if (Array.isArray(result)) {
          this.tours.set(result);
          this.destinations.set([]);
        } else {
          this.tours.set(result.tours);
          this.destinations.set(result.destinations);
        }
        this.currentPage.set(Math.min(this.currentPage(), Math.max(this.pageCount() - 1, 0)));
        this.loading.set(false);
      },
      error: (error: unknown) => {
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
}
