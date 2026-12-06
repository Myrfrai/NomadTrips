import { HttpClient, HttpParams } from '@angular/common/http';
import { inject, Injectable } from '@angular/core';
import { Observable, of, tap } from 'rxjs';

import { API_BASE_URL } from './core/app.constants';
import {
  AdminTourOverview,
  AdminManagerPayload,
  AdminUserOverview,
  AppLanguage,
  Booking,
  BookingApproval,
  BookingRequest,
  ContactRequest,
  ContactResponse,
  Destination,
  FavoriteMutationResponse,
  FavoritesResponse,
  ReviewWritePayload,
  SearchResponse,
  SupportConversation,
  SupportMessage,
  Tour,
  TourReview,
  TourFilters,
  TourReviewsResponse,
  TourWritePayload,
  UserProfile
} from './core/api.models';

@Injectable({ providedIn: 'root' })
export class ToursService {
  private readonly http = inject(HttpClient);
  private popularToursCache: Tour[] | null = null;

  getTours(filters: TourFilters, language: AppLanguage): Observable<Tour[]> {
    let params = new HttpParams().set('language', language);

    if (filters.search.trim()) {
      params = params.set('search', filters.search.trim());
    }

    if (filters.region) {
      params = params.set('region', filters.region);
    }

    if (filters.season) {
      params = params.set('season', filters.season);
    }

    if (filters.maxPrice) {
      params = params.set('maxPrice', filters.maxPrice);
    }

    return this.http.get<Tour[]>(`${API_BASE_URL}/tours`, { params });
  }

  getPopularTours(forceRefresh = false): Observable<Tour[]> {
    if (!forceRefresh && this.popularToursCache) {
      return of(this.popularToursCache);
    }

    return this.http.get<Tour[]>(`${API_BASE_URL}/tours/popular`).pipe(
      tap((tours) => this.popularToursCache = tours)
    );
  }

  getTour(id: number): Observable<Tour> {
    return this.http.get<Tour>(`${API_BASE_URL}/tours/${id}`);
  }

  getFavorites(): Observable<FavoritesResponse> {
    return this.http.get<FavoritesResponse>(`${API_BASE_URL}/favorites`);
  }

  addFavorite(tourId: number): Observable<FavoriteMutationResponse> {
    return this.http.post<FavoriteMutationResponse>(`${API_BASE_URL}/favorites/${tourId}`, {});
  }

  removeFavorite(tourId: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE_URL}/favorites/${tourId}`);
  }

  getTourReviews(id: number): Observable<TourReviewsResponse> {
    return this.http.get<TourReviewsResponse>(`${API_BASE_URL}/tours/${id}/reviews`);
  }

  createReview(id: number, payload: ReviewWritePayload): Observable<TourReview> {
    return this.http.post<TourReview>(`${API_BASE_URL}/tours/${id}/reviews`, payload).pipe(
      tap(() => this.popularToursCache = null)
    );
  }

  updateReview(id: number, payload: ReviewWritePayload): Observable<TourReview> {
    return this.http.patch<TourReview>(`${API_BASE_URL}/reviews/${id}`, payload).pipe(
      tap(() => this.popularToursCache = null)
    );
  }

  getDestinations(): Observable<Destination[]> {
    return this.http.get<Destination[]>(`${API_BASE_URL}/destinations`);
  }

  search(filters: TourFilters, language: AppLanguage): Observable<SearchResponse> {
    let params = new HttpParams().set('language', language).set('search', filters.search.trim());
    if (filters.region) params = params.set('region', filters.region);
    if (filters.season) params = params.set('season', filters.season);
    if (filters.maxPrice) params = params.set('maxPrice', filters.maxPrice);
    return this.http.get<SearchResponse>(`${API_BASE_URL}/search`, { params });
  }

  createBooking(payload: BookingRequest): Observable<Booking> {
    return this.http.post<Booking>(`${API_BASE_URL}/bookings`, payload);
  }

  getMyBookings(): Observable<Booking[]> {
    return this.http.get<Booking[]>(`${API_BASE_URL}/bookings/my`);
  }

  cancelBooking(id: number): Observable<Booking> {
    return this.http.post<Booking>(`${API_BASE_URL}/bookings/${id}/cancel`, {});
  }

  getBookingApprovals(): Observable<BookingApproval[]> {
    return this.http.get<BookingApproval[]>(`${API_BASE_URL}/bookings/approval`);
  }

  approveBooking(id: number): Observable<BookingApproval> {
    return this.http.post<BookingApproval>(`${API_BASE_URL}/bookings/${id}/approve`, {});
  }

  rejectBooking(id: number): Observable<BookingApproval> {
    return this.http.post<BookingApproval>(`${API_BASE_URL}/bookings/${id}/reject`, {});
  }

  createContactRequest(payload: ContactRequest): Observable<ContactResponse> {
    return this.http.post<ContactResponse>(`${API_BASE_URL}/contacts`, payload);
  }

  getSupportConversations(): Observable<SupportConversation[]> {
    return this.http.get<SupportConversation[]>(`${API_BASE_URL}/support/conversations`);
  }

  createSupportConversation(question: string): Observable<SupportConversation> {
    return this.http.post<SupportConversation>(`${API_BASE_URL}/support/conversations`, { question });
  }

  getSupportMessages(conversationId: number): Observable<SupportMessage[]> {
    return this.http.get<SupportMessage[]>(`${API_BASE_URL}/support/conversations/${conversationId}/messages`);
  }

  sendSupportMessage(conversationId: number, text: string): Observable<SupportMessage> {
    return this.http.post<SupportMessage>(`${API_BASE_URL}/support/conversations/${conversationId}/messages`, { text });
  }

  getAdminUsersOverview(): Observable<AdminUserOverview[]> {
    return this.http.get<AdminUserOverview[]>(`${API_BASE_URL}/admin/users-overview`);
  }

  createManager(payload: AdminManagerPayload): Observable<UserProfile> {
    return this.http.post<UserProfile>(`${API_BASE_URL}/admin/managers`, payload);
  }

  getAdminToursOverview(): Observable<AdminTourOverview[]> {
    return this.http.get<AdminTourOverview[]>(`${API_BASE_URL}/admin/tours-overview`);
  }

  createTour(payload: TourWritePayload): Observable<Tour> {
    return this.http.post<Tour>(`${API_BASE_URL}/tours`, payload);
  }

  updateTour(id: number, payload: TourWritePayload): Observable<Tour> {
    return this.http.put<Tour>(`${API_BASE_URL}/tours/${id}`, payload);
  }

  deleteTour(id: number): Observable<void> {
    return this.http.delete<void>(`${API_BASE_URL}/tours/${id}`);
  }
}
