import { CommonModule } from '@angular/common';
import { Component, computed, HostListener, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { finalize } from 'rxjs';

import { AuthService } from '../auth.service';
import { BookingFormComponent } from '../booking-form/booking-form.component';
import { getErrorKey, getErrorMessage } from '../core/api-error.util';
import { Tour, TourReview } from '../core/api.models';
import { I18nService } from '../i18n.service';
import { ToursService } from '../tours.service';
import { FavoritesService } from '../favorites.service';

@Component({
  selector: 'app-tour-detail',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, BookingFormComponent],
  templateUrl: './tour-detail.component.html',
  styleUrl: './tour-detail.component.css'
})
export class TourDetailComponent implements OnInit {
  readonly auth = inject(AuthService);
  readonly i18n = inject(I18nService);
  readonly favorites = inject(FavoritesService);
  private readonly route = inject(ActivatedRoute);
  private readonly router = inject(Router);
  private readonly toursService = inject(ToursService);
  private readonly reviewsPerPage = 3;

  readonly tour = signal<Tour | null>(null);
  readonly reviews = signal<TourReview[]>([]);
  readonly reviewPage = signal(0);
  readonly reviewPageCount = computed(() => Math.ceil(this.reviews().length / this.reviewsPerPage));
  readonly reviewPageIndexes = computed(() => Array.from({ length: this.reviewPageCount() }, (_, index) => index));
  readonly visibleReviews = computed(() => {
    const start = this.reviewPage() * this.reviewsPerPage;
    return this.reviews().slice(start, start + this.reviewsPerPage);
  });
  readonly canReview = signal(false);
  readonly canEditReview = signal(false);
  readonly editingReviewId = signal<number | null>(null);
  readonly reviewFormVisible = computed(() => this.canReview() || this.editingReviewId() !== null);
  readonly hasReviewed = signal(false);
  readonly reviewsLoading = signal(false);
  readonly reviewSubmitting = signal(false);
  readonly reviewSuccess = signal('');
  readonly reviewError = signal('');
  readonly favoriteBusy = signal(false);
  readonly loading = signal(false);
  readonly errorKey = signal('');
  readonly errorText = signal('');
  readonly error = computed(() =>
    this.errorKey() ? this.i18n.t(this.errorKey()) : this.errorText()
  );
  reviewRating = 5;
  reviewComment = '';

  ngOnInit(): void {
    this.favorites.load();
    this.route.paramMap.subscribe((params) => {
      const id = Number(params.get('id'));
      if (id) {
        this.reviews.set([]);
        this.reviewPage.set(0);
        this.canReview.set(false);
        this.canEditReview.set(false);
        this.editingReviewId.set(null);
        this.hasReviewed.set(false);
        this.reviewSuccess.set('');
        this.reviewError.set('');
        this.loadTour(id);
        this.loadReviews(id);
      }
    });
  }

  toggleFavorite(event: Event): void {
    event.preventDefault();
    const tourId = this.tour()?.id;
    if (!tourId || this.favoriteBusy()) return;
    if (!this.auth.isAuthenticated()) {
      void this.router.navigate(['/login'], { queryParams: { redirectTo: this.router.url } });
      return;
    }

    this.favoriteBusy.set(true);
    const request = this.favorites.isFavorite(tourId)
      ? this.favorites.remove(tourId)
      : this.favorites.add(tourId);
    request.pipe(finalize(() => this.favoriteBusy.set(false))).subscribe({ error: () => undefined });
  }

  private loadTour(id: number, showLoading = true): void {
    this.loading.set(showLoading);
    this.errorKey.set('');
    this.errorText.set('');

    this.toursService.getTour(id).subscribe({
      next: (tour) => {
        this.tour.set(tour);
        if (showLoading) this.loading.set(false);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key) {
          this.errorKey.set(key);
        } else {
          this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        }
        if (showLoading) {
          this.tour.set(null);
          this.loading.set(false);
        }
      }
    });
  }

  loadReviews(tourId: number): void {
    this.reviewsLoading.set(true);
    this.toursService.getTourReviews(tourId).subscribe({
      next: (response) => {
        this.reviews.set(response.reviews);
        this.reviewPage.set(Math.min(this.reviewPage(), Math.max(Math.ceil(response.reviews.length / this.reviewsPerPage) - 1, 0)));
        this.canReview.set(response.canReview);
        this.canEditReview.set(response.canEditReview);
        this.hasReviewed.set(response.hasReviewed);
        this.reviewsLoading.set(false);
      },
      error: (error) => {
        this.reviewError.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        this.reviewsLoading.set(false);
      }
    });
  }

  selectReviewPage(page: number): void {
    if (page >= 0 && page < this.reviewPageCount()) this.reviewPage.set(page);
  }

  previousReviewPage(): void {
    const count = this.reviewPageCount();
    if (count > 1) this.reviewPage.update((page) => (page - 1 + count) % count);
  }

  nextReviewPage(): void {
    const count = this.reviewPageCount();
    if (count > 1) this.reviewPage.update((page) => (page + 1) % count);
  }

  @HostListener('window:keydown', ['$event'])
  onReviewCarouselKeydown(event: KeyboardEvent): void {
    if (this.reviewPageCount() < 2 || event.altKey || event.ctrlKey || event.metaKey) return;

    const target = event.target;
    if (target instanceof HTMLElement && (
      target.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName)
    )) return;

    if (event.key === 'ArrowLeft') {
      event.preventDefault();
      this.previousReviewPage();
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      this.nextReviewPage();
    }
  }

  editReview(review: TourReview): void {
    if (!this.canEditReview() || !review.isOwn) return;
    this.editingReviewId.set(review.id);
    this.reviewRating = review.rating;
    this.reviewComment = review.comment;
    this.reviewSuccess.set('');
    this.reviewError.set('');
  }

  cancelReviewEdit(): void {
    this.editingReviewId.set(null);
    this.reviewRating = 5;
    this.reviewComment = '';
    this.reviewError.set('');
  }

  submitReview(): void {
    const tourId = this.tour()?.id;
    const comment = this.reviewComment.trim();
    if (!tourId || this.reviewSubmitting()) return;
    if (!comment || comment.length < 2 || comment.length > 100) {
      this.reviewError.set(this.i18n.t('reviews.errors.commentLength'));
      return;
    }
    if (!Number.isFinite(this.reviewRating) || this.reviewRating < 1 || this.reviewRating > 5) {
      this.reviewError.set(this.i18n.t('reviews.errors.ratingRange'));
      return;
    }

    this.reviewSubmitting.set(true);
    this.reviewSuccess.set('');
    this.reviewError.set('');
    const editingReviewId = this.editingReviewId();
    const request = editingReviewId
      ? this.toursService.updateReview(editingReviewId, { rating: this.reviewRating, comment })
      : this.toursService.createReview(tourId, { rating: this.reviewRating, comment });
    request.subscribe({
      next: () => {
        this.reviewComment = '';
        this.editingReviewId.set(null);
        this.canReview.set(false);
        this.hasReviewed.set(true);
        this.reviewSuccess.set(editingReviewId ? 'reviews.updated' : 'reviews.success');
        this.reviewSubmitting.set(false);
        this.loadTour(tourId, false);
        this.loadReviews(tourId);
      },
      error: (error) => {
        this.reviewError.set(getErrorKey(error)
          ? this.i18n.t(getErrorKey(error))
          : getErrorMessage(error, this.i18n.t('errors.generic')));
        this.reviewSubmitting.set(false);
      }
    });
  }
}
