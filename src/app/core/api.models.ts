export type AppLanguage = 'ru' | 'kz' | 'en';

export interface LocalizedText {
  ru: string;
  kz: string;
  en: string;
}

export interface TourTranslations {
  title: LocalizedText;
  summary: LocalizedText;
  duration: LocalizedText;
  departure: LocalizedText;
  heroLabel: LocalizedText;
}

export interface PhotoAttribution {
  author: string;
  sourceLabel: string;
  sourceUrl: string;
  licenseLabel: string;
  licenseUrl: string;
}

export interface Tour {
  id: number;
  slug: string;
  name: LocalizedText;
  summary: LocalizedText;
  region: LocalizedText;
  regionKey: string;
  season: LocalizedText;
  seasonKey: string;
  duration: LocalizedText;
  departure: LocalizedText;
  price: number;
  rating: number | null;
  reviewCount: number;
  popular: boolean;
  heroLabel: LocalizedText | string;
  imageUrl: string;
  imageAlt: LocalizedText;
  photoAttribution: PhotoAttribution;
  highlights: LocalizedText[];
  includes: LocalizedText[];
}

export interface TourFilters {
  search: string;
  region: string;
  season: string;
  maxPrice: string;
}

export interface Destination {
  id: number;
  name: string;
  country: string;
  description: string;
}

export interface SearchResponse {
  query: string;
  tours: Tour[];
  destinations: Destination[];
}

export interface FavoritesResponse {
  tourIds: number[];
  tours: Tour[];
}

export interface FavoriteMutationResponse {
  isFavorite: boolean;
  tourId: number;
}

export interface BookingRequest {
  tourId: number;
  fullName: string;
  phone: string;
  travelers: number;
  travelDate: string;
  comment: string;
}

export type BookingStatus = 'pending' | 'confirmed' | 'cancelled' | 'rejected';

export interface Booking {
  id: number;
  userId: number;
  tourId: number;
  tourName: LocalizedText;
  travelers: number;
  travelDate: string;
  totalPrice: number;
  status: BookingStatus;
  createdAt: string;
}

export interface BookingApproval extends Booking {
  customerName: string;
  customerEmail: string;
  phone: string;
  comment: string;
}

export interface ContactRequest {
  name: string;
  email: string;
  topic: string;
  message: string;
}

export interface ContactResponse {
  id: number;
  message: string;
}

export interface SupportMessage {
  id: number;
  senderId: number;
  senderName: string;
  senderRole: UserProfile['role'];
  text: string;
  createdAt: string;
  isOwn: boolean;
}

export interface SupportConversation {
  id: number;
  userId: number;
  userName: string;
  userEmail: string;
  assignedManagerId: number | null;
  createdAt: string;
  updatedAt: string;
  lastMessage: SupportMessage | null;
}

export interface UserProfile {
  id: number;
  name: string;
  email: string;
  role: 'traveler' | 'manager' | 'admin';
  phone?: string;
  city?: string;
  bio?: string;
  avatarUrl?: string;
  joinedAt?: string;
}

export interface LoginCredentials {
  email: string;
  password: string;
}

export interface RegisterPayload extends LoginCredentials {
  name: string;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: UserProfile;
}

export interface AuthChallenge {
  challengeId: string;
  maskedEmail: string;
  expiresInSeconds: number;
  resendAfterSeconds: number;
  developmentEmail: boolean;
}

export interface ProfileUpdate {
  name: string;
  phone: string;
  city: string;
  bio: string;
}

export interface TourWritePayload {
  destination?: number | null;
  destination_name?: string;
  destination_description?: string;
  slug: string;
  title: string;
  summary: string;
  translations: TourTranslations;
  region_key: string;
  season_key: string;
  duration_text: string;
  departure_city: string;
  price: number;
  hero_label: string;
  image_url: string;
  is_published: boolean;
}

export interface AdminOwnedTourSummary {
  id: number;
  title: string;
  slug: string;
}

export interface AdminBookedTourSummary {
  bookingId: number;
  tourId: number;
  tourTitle: string;
  status: BookingStatus;
}

export interface AdminUserOverview {
  id: number;
  email: string;
  username: string;
  role: UserProfile['role'];
  ownedTours: AdminOwnedTourSummary[];
  bookedTours: AdminBookedTourSummary[];
}

export interface AdminManagerPayload {
  email: string;
  password: string;
}

export interface AdminTourOverview {
  id: number;
  title: string;
  slug: string;
  summary: string;
  translations: TourTranslations;
  owner: {
    id: number;
    email: string;
    username: string;
  };
  destination: {
    id: number;
    name: string;
    country: string;
  };
  destinationId: number;
  bookingsCount: number;
  price: number;
  regionKey: string;
  seasonKey: string;
  durationText: string;
  departureCity: string;
  rating: number | null;
  reviewCount: number;
  popular: boolean;
  heroLabel: string;
  imageUrl: string;
  isPublished: boolean;
}

export interface TourReview {
  id: number;
  rating: number;
  comment: string;
  createdAt: string;
  authorName: string | null;
  isOwn: boolean;
}

export interface TourReviewsResponse {
  reviews: TourReview[];
  canReview: boolean;
  canEditReview: boolean;
  hasReviewed: boolean;
}

export interface ReviewWritePayload {
  rating: number;
  comment: string;
}
