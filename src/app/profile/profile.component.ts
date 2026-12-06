import { CommonModule } from '@angular/common';
import { Component, computed, HostListener, inject, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { catchError, forkJoin, of } from 'rxjs';

import { AuthService } from '../auth.service';
import { getErrorKey, getErrorMessage } from '../core/api-error.util';
import {
  AdminTourOverview,
  AdminUserOverview,
  Booking,
  BookingApproval,
  Destination,
  LocalizedText,
  ProfileUpdate,
  TourTranslations,
  TourWritePayload
} from '../core/api.models';
import { I18nService } from '../i18n.service';
import { ToursService } from '../tours.service';
import { FavoritesService } from '../favorites.service';

interface TourFormModel {
  id: number | null;
  destination: number | null;
  destination_name: string;
  destination_description: string;
  slug: string;
  translations: TourTranslations;
  region_key: string;
  season_key: string;
  price: number;
  image_url: string;
  is_published: boolean;
}

const emptyText = (): LocalizedText => ({ ru: '', kz: '', en: '' });
const emptyTranslations = (): TourTranslations => ({
  title: emptyText(),
  summary: emptyText(),
  duration: emptyText(),
  departure: emptyText(),
  heroLabel: emptyText()
});

const createTourForm = (): TourFormModel => ({
  id: null,
  destination: null,
  destination_name: '',
  destination_description: '',
  slug: '',
  translations: emptyTranslations(),
  region_key: '',
  season_key: '',
  price: 0,
  image_url: '',
  is_published: true
});

@Component({
  selector: 'app-profile',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink],
  templateUrl: './profile.component.html',
  styleUrl: './profile.component.css'
})
export class ProfileComponent implements OnInit {
  readonly auth = inject(AuthService);
  readonly i18n = inject(I18nService);
  readonly favorites = inject(FavoritesService);
  private readonly toursService = inject(ToursService);
  private readonly adminTourPageSize = 3;

  readonly bookings = signal<Booking[]>([]);
  readonly approvalBookings = signal<BookingApproval[]>([]);
  readonly adminUsers = signal<AdminUserOverview[]>([]);
  readonly adminTours = signal<AdminTourOverview[]>([]);
  readonly adminTourPage = signal(0);
  readonly adminTourPageCount = computed(() => Math.ceil(this.adminTours().length / this.adminTourPageSize));
  readonly adminTourPageIndexes = computed(() =>
    Array.from({ length: this.adminTourPageCount() }, (_, index) => index)
  );
  readonly visibleAdminTours = computed(() => {
    const start = this.adminTourPage() * this.adminTourPageSize;
    return this.adminTours().slice(start, start + this.adminTourPageSize);
  });
  readonly destinations = signal<Destination[]>([]);
  readonly loading = signal(false);
  readonly savingTour = signal(false);
  readonly deletingTourId = signal<number | null>(null);
  readonly errorKey = signal('');
  readonly errorText = signal('');
  readonly error = computed(() =>
    this.errorKey() ? this.i18n.t(this.errorKey()) : this.errorText()
  );
  readonly success = signal('');
  readonly activeBookingId = signal<number | null>(null);
  readonly profileSaving = signal(false);
  readonly avatarUploading = signal(false);
  readonly creatingManager = signal(false);
  readonly reviewingBookingId = signal<number | null>(null);
  readonly profileErrorKey = signal('');
  readonly profileNoticeKey = signal('');
  readonly isAdmin = computed(() => this.auth.user()?.role === 'admin');
  readonly isManager = computed(() => this.auth.user()?.role === 'manager');
  readonly canApproveBookings = computed(() => this.isAdmin() || this.isManager());
  readonly editorLanguages = [
    { code: 'ru', label: 'Русский' },
    { code: 'kz', label: 'Қазақша' },
    { code: 'en', label: 'English' }
  ] as const;

  tourForm = createTourForm();
  managerEmail = '';
  managerPassword = '';
  profileForm: ProfileUpdate = {
    name: this.auth.user()?.name ?? '',
    phone: this.auth.user()?.phone ?? '',
    city: this.auth.user()?.city ?? '',
    bio: this.auth.user()?.bio ?? ''
  };

  ngOnInit(): void {
    this.favorites.load();
    this.refreshDashboard();
  }

  removeFavorite(tourId: number): void {
    this.favorites.remove(tourId).subscribe({ error: () => undefined });
  }

  refreshDashboard(): void {
    this.loading.set(true);
    this.errorKey.set('');
    this.errorText.set('');
    this.success.set('');

    this.auth.loadProfile().pipe(catchError(() => of(this.auth.user()))).subscribe((user) => {
      if (user) this.syncProfileForm(user);
      this.loadDashboardData();
    });
  }

  private loadDashboardData(): void {
    const request = this.isAdmin()
      ? forkJoin({
          bookings: this.toursService.getMyBookings(),
          destinations: this.toursService.getDestinations(),
          adminUsers: this.toursService.getAdminUsersOverview(),
          adminTours: this.toursService.getAdminToursOverview(),
          approvalBookings: this.toursService.getBookingApprovals()
        })
      : this.isManager()
        ? forkJoin({
            bookings: this.toursService.getMyBookings(),
            destinations: this.toursService.getDestinations(),
            approvalBookings: this.toursService.getBookingApprovals()
          })
      : forkJoin({
          bookings: this.toursService.getMyBookings(),
          destinations: this.toursService.getDestinations()
        });

    request.subscribe({
      next: (response) => {
        this.bookings.set(response.bookings);
        this.destinations.set(response.destinations);
        this.adminUsers.set(
          'adminUsers' in response ? (response.adminUsers as AdminUserOverview[]) : []
        );
        this.adminTours.set(
          'adminTours' in response ? (response.adminTours as AdminTourOverview[]) : []
        );
        this.adminTourPage.set(
          Math.min(this.adminTourPage(), Math.max(this.adminTourPageCount() - 1, 0))
        );
        this.approvalBookings.set(
          'approvalBookings' in response ? (response.approvalBookings as BookingApproval[]) : []
        );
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

  selectAdminTourPage(page: number): void {
    if (page >= 0 && page < this.adminTourPageCount()) this.adminTourPage.set(page);
  }

  previousAdminTourPage(): void {
    const count = this.adminTourPageCount();
    if (count > 1) this.adminTourPage.update((page) => (page - 1 + count) % count);
  }

  nextAdminTourPage(): void {
    const count = this.adminTourPageCount();
    if (count > 1) this.adminTourPage.update((page) => (page + 1) % count);
  }

  @HostListener('window:keydown', ['$event'])
  onAdminTourCarouselKeydown(event: KeyboardEvent): void {
    if (!this.isAdmin() || this.adminTourPageCount() < 2 || event.altKey || event.ctrlKey || event.metaKey) return;

    const target = event.target;
    if (target instanceof HTMLElement && (
      target.isContentEditable || ['INPUT', 'SELECT', 'TEXTAREA'].includes(target.tagName)
    )) return;

    if (event.key === 'ArrowLeft') {
      event.preventDefault();
      this.previousAdminTourPage();
    } else if (event.key === 'ArrowRight') {
      event.preventDefault();
      this.nextAdminTourPage();
    }
  }

  createManager(): void {
    this.creatingManager.set(true);
    this.errorKey.set('');
    this.errorText.set('');
    this.success.set('');
    this.toursService.createManager({ email: this.managerEmail.trim(), password: this.managerPassword }).subscribe({
      next: () => {
        this.managerEmail = '';
        this.managerPassword = '';
        this.success.set('admin.managerCreated');
        this.toursService.getAdminUsersOverview().subscribe({
          next: (users) => this.adminUsers.set(users),
          error: () => undefined
        });
        this.creatingManager.set(false);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key !== 'errors.generic') this.errorKey.set(key);
        else this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        this.creatingManager.set(false);
      }
    });
  }

  approveBooking(bookingId: number): void {
    this.reviewingBookingId.set(bookingId);
    this.errorKey.set('');
    this.errorText.set('');
    this.toursService.approveBooking(bookingId).subscribe({
      next: () => {
        this.approvalBookings.update((bookings) => bookings.filter((booking) => booking.id !== bookingId));
        this.success.set('admin.bookingApproved');
        this.reviewingBookingId.set(null);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key !== 'errors.generic') this.errorKey.set(key);
        else this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        this.reviewingBookingId.set(null);
      }
    });
  }

  rejectBooking(bookingId: number): void {
    this.reviewingBookingId.set(bookingId);
    this.errorKey.set('');
    this.errorText.set('');
    this.success.set('');
    this.toursService.rejectBooking(bookingId).subscribe({
      next: () => {
        this.approvalBookings.update((bookings) => bookings.filter((booking) => booking.id !== bookingId));
        this.success.set('admin.bookingRejected');
        this.reviewingBookingId.set(null);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key !== 'errors.generic') this.errorKey.set(key);
        else this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        this.reviewingBookingId.set(null);
      }
    });
  }

  cancelBooking(bookingId: number): void {
    this.activeBookingId.set(bookingId);
    this.errorKey.set('');
    this.errorText.set('');
    this.success.set('');

    this.toursService.cancelBooking(bookingId).subscribe({
      next: (updatedBooking) => {
        this.bookings.update((bookings) =>
          bookings.map((booking) => (booking.id === bookingId ? updatedBooking : booking))
        );
        this.success.set('profile.cancelSuccess');
        this.activeBookingId.set(null);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key) {
          this.errorKey.set(key);
        } else {
          this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        }
        this.activeBookingId.set(null);
      }
    });
  }

  submitTour(): void {
    if (!this.isAdmin()) {
      return;
    }

    if (!this.tourForm.destination) {
      if (!this.tourForm.destination_name.trim()) {
        this.errorKey.set('admin.destinationRequired');
        return;
      }
    }

    this.savingTour.set(true);
    this.errorKey.set('');
    this.errorText.set('');
    this.success.set('');

    const translations = this.tourForm.translations;
    const trimText = (value: LocalizedText): LocalizedText => ({
      ru: value.ru.trim(),
      kz: value.kz.trim(),
      en: value.en.trim()
    });
    const normalizedTranslations: TourTranslations = {
      title: trimText(translations.title),
      summary: trimText(translations.summary),
      duration: trimText(translations.duration),
      departure: trimText(translations.departure),
      heroLabel: trimText(translations.heroLabel)
    };

    const payload: TourWritePayload = {
      destination: this.tourForm.destination,
      destination_name: this.tourForm.destination_name.trim(),
      destination_description: this.tourForm.destination_description.trim(),
      slug: this.tourForm.slug.trim(),
      title: normalizedTranslations.title.en,
      summary: normalizedTranslations.summary.en,
      translations: normalizedTranslations,
      region_key: this.tourForm.region_key.trim(),
      season_key: this.tourForm.season_key.trim(),
      duration_text: normalizedTranslations.duration.en,
      departure_city: normalizedTranslations.departure.en,
      price: Number(this.tourForm.price),
      hero_label: normalizedTranslations.heroLabel.en,
      image_url: this.tourForm.image_url.trim(),
      is_published: this.tourForm.is_published
    };

    const request = this.tourForm.id
      ? this.toursService.updateTour(this.tourForm.id, payload)
      : this.toursService.createTour(payload);

    request.subscribe({
      next: () => {
        this.success.set(this.tourForm.id ? 'admin.tourUpdated' : 'admin.tourCreated');
        this.resetTourForm();
        this.refreshDashboard();
        this.savingTour.set(false);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key) {
          this.errorKey.set(key);
        } else {
          this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        }
        this.savingTour.set(false);
      }
    });
  }

  editTour(tour: AdminTourOverview): void {
    this.tourForm = {
      id: tour.id,
      destination: tour.destinationId,
      destination_name: tour.destination.name,
      destination_description: '',
      slug: tour.slug,
      translations: {
        title: { ...tour.translations.title },
        summary: { ...tour.translations.summary },
        duration: { ...tour.translations.duration },
        departure: { ...tour.translations.departure },
        heroLabel: { ...tour.translations.heroLabel }
      },
      region_key: tour.regionKey,
      season_key: tour.seasonKey,
      price: tour.price,
      image_url: tour.imageUrl,
      is_published: tour.isPublished
    };
    this.success.set('');
    this.errorKey.set('');
    this.errorText.set('');
  }

  deleteTour(tourId: number): void {
    if (!this.isAdmin()) {
      return;
    }

    this.deletingTourId.set(tourId);
    this.errorKey.set('');
    this.errorText.set('');
    this.success.set('');

    this.toursService.deleteTour(tourId).subscribe({
      next: () => {
        this.success.set('admin.tourDeleted');
        if (this.tourForm.id === tourId) {
          this.resetTourForm();
        }
        this.refreshDashboard();
        this.deletingTourId.set(null);
      },
      error: (error) => {
        const key = getErrorKey(error);
        if (key) {
          this.errorKey.set(key);
        } else {
          this.errorText.set(getErrorMessage(error, this.i18n.t('errors.generic')));
        }
        this.deletingTourId.set(null);
      }
    });
  }

  resetTourForm(): void {
    this.tourForm = {
      ...createTourForm()
    };
  }

  saveProfile(): void {
    this.profileSaving.set(true);
    this.profileErrorKey.set('');
    this.profileNoticeKey.set('');
    this.auth.updateProfile(this.profileForm).subscribe({
      next: (user) => {
        this.syncProfileForm(user);
        this.profileNoticeKey.set('profile.saved');
        this.profileSaving.set(false);
      },
      error: (error) => {
        this.profileErrorKey.set(getErrorKey(error));
        this.profileSaving.set(false);
      }
    });
  }

  onAvatarSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    input.value = '';
    if (!file) return;
    if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 2 * 1024 * 1024) {
      this.profileErrorKey.set('profile.invalidAvatar');
      return;
    }
    this.avatarUploading.set(true);
    this.profileErrorKey.set('');
    this.profileNoticeKey.set('');
    this.auth.uploadAvatar(file).subscribe({
      next: () => {
        this.profileNoticeKey.set('profile.avatarSaved');
        this.avatarUploading.set(false);
      },
      error: (error) => {
        this.profileErrorKey.set(getErrorKey(error));
        this.avatarUploading.set(false);
      }
    });
  }

  removeAvatar(): void {
    this.avatarUploading.set(true);
    this.profileErrorKey.set('');
    this.auth.removeAvatar().subscribe({
      next: () => {
        this.profileNoticeKey.set('profile.avatarRemoved');
        this.avatarUploading.set(false);
      },
      error: (error) => {
        this.profileErrorKey.set(getErrorKey(error));
        this.avatarUploading.set(false);
      }
    });
  }

  private syncProfileForm(user: { name: string; phone?: string; city?: string; bio?: string }): void {
    this.profileForm = {
      name: user.name,
      phone: user.phone ?? '',
      city: user.city ?? '',
      bio: user.bio ?? ''
    };
  }
}
