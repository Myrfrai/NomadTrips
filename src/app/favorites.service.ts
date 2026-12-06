import { inject, Injectable, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';

import { AuthService } from './auth.service';
import { Tour } from './core/api.models';
import { ToursService } from './tours.service';

@Injectable({ providedIn: 'root' })
export class FavoritesService {
  private readonly auth = inject(AuthService);
  private readonly toursService = inject(ToursService);

  readonly ids = signal<ReadonlySet<number>>(new Set());
  readonly tours = signal<Tour[]>([]);

  load(): void {
    if (!this.auth.isAuthenticated()) {
      this.ids.set(new Set());
      this.tours.set([]);
      return;
    }

    this.toursService.getFavorites().subscribe({
      next: (response) => {
        this.ids.set(new Set(response.tourIds));
        this.tours.set(response.tours);
      },
      error: () => undefined
    });
  }

  isFavorite(tourId: number): boolean {
    return this.ids().has(tourId);
  }

  add(tourId: number): Observable<unknown> {
    return this.toursService.addFavorite(tourId).pipe(
      tap(() => this.updateIds(tourId, true))
    );
  }

  remove(tourId: number): Observable<void> {
    return this.toursService.removeFavorite(tourId).pipe(
      tap(() => {
        this.updateIds(tourId, false);
        this.tours.update((tours) => tours.filter((tour) => tour.id !== tourId));
      })
    );
  }

  private updateIds(tourId: number, favorite: boolean): void {
    const next = new Set(this.ids());
    if (favorite) next.add(tourId);
    else next.delete(tourId);
    this.ids.set(next);
  }
}
