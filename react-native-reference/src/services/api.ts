import Constants from 'expo-constants';
import { getToken, setToken, removeToken } from './secureStorage';
import {
  User,
  Trip,
  TripStop,
  LoyaltySummary,
  TrackingSnapshot,
  ManageableTrackingTrip,
  DriverLocationPayload,
  ApiId,
  SafetyIncidentAlert,
  SafetyIncidentReportPayload,
} from '../types';
import { assertJsonBodyHasNoUnsafeIntegers, assertNoUnsafeIntegers } from '../utils/safeIntegers';

export interface LoginData {
  // username previously accepted email or phone; password reused as PIN in new flow
  username: string;
  password: string; // PIN (4 digits) for phone logins
}

export interface RegisterData {
  first_name: string;
  last_name: string;
  phone: string;
  pin: string;
  email?: string | null; // optional now
}

export interface AuthResponse {
  user: User;
  token: string;
}

interface SearchTripsParams {
  departure_city?: string;
  arrival_city?: string;
  departure_date?: string;
}

type JsonRecord = Record<string, unknown>;

const isRecord = (value: unknown): value is JsonRecord =>
  typeof value === 'object' && value !== null && !Array.isArray(value);

const extractList = <T>(value: unknown, keys = ['results', 'data']): T[] | null => {
  if (Array.isArray(value)) return value as T[];
  if (!isRecord(value)) return null;
  for (const key of keys) {
    if (Array.isArray(value[key])) return value[key] as T[];
  }
  return null;
};

const configExtra: unknown = Constants.expoConfig?.extra;
const manifest: unknown = Constants.manifest;
const manifestExtra: unknown = isRecord(manifest) ? manifest.extra : undefined;
const extraValue = (key: string): unknown =>
  (isRecord(configExtra) ? configExtra[key] : undefined)
  ?? (isRecord(manifestExtra) ? manifestExtra[key] : undefined);
/*
const expoApiBaseUrl =
  (Constants.expoConfig?.extra as any)?.EXPO_PUBLIC_API_BASE_URL ||
  (Constants.manifest as any)?.extra?.EXPO_PUBLIC_API_BASE_URL;
const rawApiBaseUrl =
  expoApiBaseUrl || process.env.EXPO_PUBLIC_API_BASE_URL || process.env.API_BASE_URL;
const API_BASE_URL = (() => {
  const candidate = rawApiBaseUrl?.trim();
  if (candidate && candidate.length > 0) {
    const clean = candidate.replace(/\/$/, '');
    return clean.endsWith('/api') ? clean : `${clean}/api`;
  }
  return 'https://api.evex-tg.com/api';
})();
*/
const resolveApiBase = () => {
  // Expo/React Native: prefer build-time extra or env vars
  const expoExtra = extraValue('EXPO_PUBLIC_API_BASE_URL');
  const nodeEnv = process.env.EXPO_PUBLIC_API_BASE_URL || process.env.API_BASE_URL;
  const raw = expoExtra || nodeEnv;
  if (raw) {
    const clean = String(raw).trim().replace(/\/$/, '');
    return /\/api(?:\/v\d+)?$/.test(clean) ? clean : `${clean}/api/v1`;
  }
  return 'https://api.evex-tg.com/api/v1';
};
const API_BASE_URL = resolveApiBase();
const TIMEOUT = 60000; // 60s pour gérer les cold starts Render (30s+ de démarrage)

export class ApiError extends Error {
  status: number;
  payload: unknown;

  constructor(message: string, status: number, payload: unknown) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
  }
}

const mobilePaymentsFlag =
  extraValue('EXPO_PUBLIC_MOBILE_PAYMENTS_ENABLED') ??
  process.env.EXPO_PUBLIC_MOBILE_PAYMENTS_ENABLED ??
  'false';

// Mode test réversible : false court-circuite entièrement le paiement dans l'écran mobile.
export const MOBILE_PAYMENTS_ENABLED = ['1', 'true', 'yes'].includes(
  String(mobilePaymentsFlag).trim().toLowerCase()
);
export const SIMULATE_QOS_PAYMENTS = !MOBILE_PAYMENTS_ENABLED;

async function handleResponse<T>(response: Response): Promise<T> {
  const contentType = response.headers.get('content-type');
  const isJson = contentType && contentType.includes('application/json');
  let data: unknown;

  try {
    data = isJson ? await response.json() : await response.text();
  } catch (parseError) {
    console.error('❌ Erreur de parsing de la réponse:', parseError);
    data = null;
  }

  if (isJson && data !== null) {
    assertNoUnsafeIntegers(data, 'réponse');
  }

  if (!response.ok) {
    const log = [401, 403].includes(response.status) ? console.warn : console.error;
    log('Réponse API refusée:', {
      status: response.status,
      statusText: response.statusText,
      contentType: contentType
    });

    if (isJson && isRecord(data)) {
      if (typeof data.detail === 'string') {
        throw new ApiError(data.detail, response.status, data);
      }
      if (typeof data.message === 'string') {
        throw new ApiError(data.message, response.status, data);
      }
      const firstError = Object.values(data)[0];
      if (Array.isArray(firstError) && firstError[0]) {
        throw new ApiError(String(firstError[0]), response.status, data);
      } else if (typeof firstError === 'string') {
        throw new ApiError(firstError, response.status, data);
      }
    }

    const errorMessage = `Erreur ${response.status}: ${response.statusText}`;
    throw new ApiError(errorMessage, response.status, data);
  }

  return data as T;
}

async function fetchWithTimeout(
  resource: string,
  options: RequestInit = {},
  timeoutMs = TIMEOUT,
): Promise<Response> {
  const controller = new AbortController();
  const id = setTimeout(() => controller.abort(), timeoutMs);

  try {
    assertJsonBodyHasNoUnsafeIntegers(options.body);
    const response = await fetch(resource, {
      ...options,
      signal: controller.signal,
    });
    clearTimeout(id);
    return response;
  } catch (error) {
    clearTimeout(id);
    if (error instanceof Error) {
      if (error.name === 'AbortError') {
        throw new Error('La requête a pris trop de temps à répondre');
      }
      if (error.message === 'Network request failed') {
        throw new Error('Impossible de se connecter au serveur. Vérifiez votre connexion internet.');
      }
    }
    throw error;
  }
}

async function request<T>(
  endpoint: string,
  options: RequestInit & { authenticated?: boolean } = {},
  timeoutMs = TIMEOUT,
): Promise<T> {
  const { authenticated = true, ...fetchOptions } = options;
  const token = authenticated ? await getToken() : null;
  const primaryUrl = `${API_BASE_URL}${endpoint}`;
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Token ${token}` } : {}),
    ...fetchOptions.headers,
  } as Record<string, string>;

  if (__DEV__) console.log('🌐 API Request:', fetchOptions.method || 'GET', endpoint);

  try {
    const response = await fetchWithTimeout(primaryUrl, { ...fetchOptions, headers }, timeoutMs);
    if (__DEV__) console.log('🌐 API Response:', response.status, endpoint);
    return await handleResponse<T>(response);
  } catch (error) {
    if (error instanceof ApiError && [401, 403].includes(error.status)) {
      console.warn('Session refusée par l’API:', error.message);
    } else {
      console.error('Erreur de requête API:', error);
    }
    throw error;
  }
}

export async function login(data: LoginData): Promise<AuthResponse> {
  try {
    // For phone+pin: send phone and pin. For legacy email use email + password.
    const payload: { email?: string; password?: string; phone?: string; pin?: string; username?: string } = {};
    if (data.username && data.username.includes('@')) {
      payload.email = data.username;
      payload.password = data.password;
    } else if (data.username) {
      payload.phone = data.username;
      payload.pin = data.password; // new API expects 'pin'
    }
    // Keep username for backward compatibility
    payload.username = data.username;

    const response = await request<AuthResponse>('/login/', {
      method: 'POST',
      body: JSON.stringify(payload),
      authenticated: false,
    });
    await setToken(response.token);
    return response;
  } catch (error) {
    console.error('Erreur de connexion:', error);
    throw error;
  }
}

export async function register(data: RegisterData): Promise<AuthResponse> {
  try {
    // New phone+pin registration payload. Email is optional.
    const body: RegisterData = {
      first_name: data.first_name,
      last_name: data.last_name,
      phone: data.phone,
      pin: data.pin,
    };
    if (data.email) body.email = data.email;

    const response = await request<Partial<AuthResponse> & Partial<User> & { token: string }>('/register/', {
      method: 'POST',
      body: JSON.stringify(body),
      authenticated: false,
    });

    // Normalisation similaire au précédent
    let normalizedResponse: AuthResponse;

    if (response.user && response.token) {
      normalizedResponse = { token: response.token, user: response.user };
    } else if (response.token) {
      const { token, ...userData } = response;
      normalizedResponse = {
        token,
        user: userData as User,
      };
    } else {
      throw new Error('Réponse d\'inscription invalide');
    }

    await setToken(normalizedResponse.token);
    return normalizedResponse;
  } catch (error) {
    console.error('Erreur d\'inscription:', error);
    throw error;
  }
}

export async function logout(): Promise<void> {
  try {
    await removeToken();
  } catch (error) {
    console.error('Erreur de déconnexion:', error);
    throw error;
  }
}

export async function getCurrentUser(): Promise<User> {
  try {
    return await request<User>('/me/');
  } catch (error) {
    if (!(error instanceof ApiError && [401, 403].includes(error.status))) {
      console.error('Erreur de récupération du profil:', error);
    }
    throw error;
  }
}

export async function getLoyaltySummary(): Promise<LoyaltySummary> {
  try {
    return await request<LoyaltySummary>('/loyalty/');
  } catch (error) {
    console.error('Erreur de récupération des XP:', error);
    throw error;
  }
}

export async function getManageableTrackingTrips(): Promise<ManageableTrackingTrip[]> {
  return request<ManageableTrackingTrip[]>('/tracking/trips/');
}

export async function getTripTracking(tripId: ApiId): Promise<TrackingSnapshot> {
  return request<TrackingSnapshot>(`/scheduled_trips/${tripId}/tracking/`);
}

export async function startTripTracking(tripId: ApiId): Promise<TrackingSnapshot> {
  return request<TrackingSnapshot>(`/scheduled_trips/${tripId}/tracking/start/`, {
    method: 'POST',
    body: JSON.stringify({}),
  });
}

export async function sendTripPosition(
  tripId: ApiId,
  location: DriverLocationPayload,
): Promise<TrackingSnapshot> {
  return request<TrackingSnapshot>(`/scheduled_trips/${tripId}/tracking/position/`, {
    method: 'POST',
    body: JSON.stringify(location),
  });
}

export async function stopTripTracking(tripId: ApiId): Promise<TrackingSnapshot> {
  return request<TrackingSnapshot>(`/scheduled_trips/${tripId}/tracking/stop/`, {
    method: 'POST',
    body: JSON.stringify({}),
  });
}

export async function reportTripIncident(
  tripId: ApiId,
  payload: SafetyIncidentReportPayload,
): Promise<SafetyIncidentAlert> {
  return request<SafetyIncidentAlert>(`/scheduled_trips/${tripId}/incidents/`, {
    method: 'POST',
    body: JSON.stringify(payload),
  }, 10_000);
}

export async function getTrips(params?: SearchTripsParams): Promise<Trip[]> {
  try {
    const searchParams = new URLSearchParams();
    if (params?.departure_city) {
      searchParams.append('departure_city', params.departure_city);
    }
    if (params?.arrival_city) {
      searchParams.append('arrival_city', params.arrival_city);
    }
    if (params?.departure_date) {
      searchParams.append('departure_date', params.departure_date);
    }

    const queryString = searchParams.toString();
    const endpoint = `/scheduled_trips/${queryString ? `?${queryString}` : ''}`;

    const response = await request<unknown>(endpoint, { authenticated: false });
    const trips = extractList<Trip>(response, ['trips', 'results', 'data']);
    if (trips) return trips;
    // Fallback: aucune forme reconnue

    throw new Error('Réponse inattendue du serveur pour la liste des trajets');
  } catch (error) {
    console.error('Erreur de récupération des voyages:', error);
    throw error;
  }
}

export async function getTripDetails(tripId: string): Promise<Trip> {
  try {
    const response = await request<Trip>(`/scheduled_trips/${tripId}/`, { authenticated: false });
    return response;
  } catch (error) {
    console.error(`Error fetching trip details for ${tripId}:`, error);
    throw error;
  }
};

export async function getTripStops(tripId: string): Promise<TripStop[]> {
  try {
    const response = await request<unknown>(`/scheduled_trips/${tripId}/stops/`, { authenticated: false });
    const stops = extractList<TripStop>(response);
    if (stops) return stops;
    throw new Error('Réponse inattendue du serveur pour la liste des arrêts');
  } catch (error) {
    console.error(`Erreur de récupération des arrêts pour le trajet ${tripId}:`, error);
    throw error;
  }
}

export interface SegmentPriceResponse {
  price: number;
}

export async function getSegmentPrice(
  tripId: string | number,
  originStopId: string | number,
  destinationStopId: string | number
): Promise<SegmentPriceResponse> {
  try {
    const endpoint = `/scheduled_trips/${tripId}/price/?origin_stop_id=${originStopId}&destination_stop_id=${destinationStopId}`;
    const response = await request<SegmentPriceResponse>(endpoint, { authenticated: false });
    return response;
  } catch (error) {
    console.error(
      `Erreur lors de la récupération du prix du segment pour le trajet ${tripId} entre ${originStopId} et ${destinationStopId}:`,
      error
    );
    throw error;
  }
}

export interface BookingData {
  scheduled_trip: string | number;
  passenger_name: string;
  passenger_email: string;
  passenger_phone: string;
  seat_number: string;
  origin_stop: string | number | null;
  destination_stop: string | number | null;
}

export interface MobileBooking {
  id: ApiId;
  reference?: string;
  ticket_reference?: string;
  passenger_full_name?: string;
  passenger_name?: string;
  scheduled_trip_date?: string;
  travel_date?: string;
  total_price?: number | string;
  seat_number?: string;
  status?: string;
  scheduled_trip?: ApiId | null;
  origin_stop?: ApiId | null;
  destination_stop?: ApiId | null;
  trip_details?: Partial<Trip['trip_info']>;
  trip_info?: Partial<Trip['trip_info']>;
  qr_payload?: Record<string, string | number> | null;
}

export type QosOperator = 'flooz' | 'tmoney';

export interface InitiateQosPaymentPayload {
  voyage_id: number | string;
  numero_siege: number | string;
  client_nom: string;
  client_telephone: string;
  montant_billet: number | string;
  montant_total?: number | string;
  operateur: QosOperator;
  ville_depart?: string;
  ville_arrivee?: string;
}

export interface InitiateQosPaymentResponse {
  reference_evex: string;
  transaction_id: string;
  montant_billet: number;
  frais_evex: number;
  montant_total: number;
  operateur: QosOperator;
  siege: string;
  expires_dans: string;
}

export interface VerifyQosPaymentResponse {
  reference: string;
  statut: 'en_attente' | 'paye' | 'echoue' | 'expire' | 'remboursement_requis' | 'rembourse' | 'a_rapprocher';
  montant_total: number;
  frais_evex: number;
  montant_billet: number;
  siege: string;
  paye: boolean;
  message: string;
  qr_payload: Record<string, string | number> | null;
}

export async function createBooking(data: BookingData): Promise<MobileBooking> {
  try {
    const response = await request<MobileBooking>('/bookings/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    return response;
  } catch (error) {
    console.error('Erreur lors de la création de la réservation:', error);
    throw error;
  }
}

export async function initiateQosPayment(data: InitiateQosPaymentPayload): Promise<InitiateQosPaymentResponse> {
  try {
    if (SIMULATE_QOS_PAYMENTS) {
      console.log('⚠️ simulate QoS payment - initiateQosPayment short-circuit');
      const nowRef = `SIM-${Date.now()}`;
      const montant_billet = Number(data.montant_billet || 0);
      const montant_total = Number(data.montant_total ?? (montant_billet || 0));
      return {
        reference_evex: nowRef,
        transaction_id: nowRef,
        montant_billet,
        frais_evex: Math.max(montant_total - montant_billet, 0),
        montant_total,
        operateur: data.operateur,
        siege: String(data.numero_siege),
        expires_dans: '5 minutes',
      } as InitiateQosPaymentResponse;
    }
    return await request<InitiateQosPaymentResponse>('/payment/initier/', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  } catch (error) {
    console.error('Erreur lors de l initialisation du paiement QOS:', error);
    throw error;
  }
}

export async function verifyQosPayment(reference: string): Promise<VerifyQosPaymentResponse> {
  try {
    if (SIMULATE_QOS_PAYMENTS) {
      console.log('⚠️ simulate QoS payment - verifyQosPayment short-circuit for', reference);
      return {
        reference,
        statut: 'paye',
        montant_total: 0,
        frais_evex: 0,
        montant_billet: 0,
        siege: '',
        paye: true,
        message: 'Simulation: paiement confirme',
        qr_payload: null,
      } as VerifyQosPaymentResponse;
    }
    return await request<VerifyQosPaymentResponse>(
      `/payment/verifier/${encodeURIComponent(reference)}/`,
    );
  } catch (error) {
    console.error('Erreur lors de la verification du paiement QOS:', error);
    throw error;
  }
}

export async function getMyBookings(): Promise<MobileBooking[]> {
  try {
    console.log('📡 Appel API vers /my-bookings/');
    const response = await request<unknown>('/my-bookings/', {
      method: 'GET',
    });

    // Gérer les différents formats de réponse du backend
    const bookings = extractList<MobileBooking>(response);
    if (bookings) return bookings;

    throw new Error('Format de réponse inattendu pour /my-bookings/.');
  } catch (error) {
    console.error('💥 Erreur lors de la récupération des réservations:', error);
    throw error;
  }
}

export interface City {
  id: ApiId;
  name: string;
}

export interface PartnerStation {
  id: string;
  name: string;
  city_id: ApiId;
  city_name: string;
  region: string;
  address: string;
  phone: string;
  latitude: string | number | null;
  longitude: string | number | null;
  has_coordinates: boolean;
}

export interface PartnerReview {
  id: ApiId;
  rating: number;
  comment: string;
  created_at: string;
  passenger_name: string;
  route: string;
}

export interface PartnerEligibleBooking {
  id: ApiId;
  reference: string;
  route: string;
  travel_date: string | null;
  existing_rating: number | null;
  existing_comment: string;
}

export interface PartnerCompany {
  id: ApiId;
  name: string;
  description: string;
  address: string;
  phone: string;
  email: string;
  website: string | null;
  logo: string | null;
  rating_average: number;
  review_count: number;
  stations_count: number;
  cities: string[];
  active_trips_count: number;
  stations: PartnerStation[];
  rating_distribution?: Record<string, number>;
  reviews?: PartnerReview[];
  eligible_bookings?: PartnerEligibleBooking[];
}

export interface AISearchCriteria {
  departure_city: string | null;
  arrival_city: string | null;
  travel_date: string | null;
  time_period: 'morning' | 'afternoon' | 'evening' | 'any' | null;
  max_price: number | null;
  passengers: number;
  sort_by: 'recommended' | 'price' | 'departure' | 'duration';
  reply: string;
}

export interface AISearchResponse {
  criteria: AISearchCriteria;
  provider: 'openai' | 'fallback';
  missing: string[];
  trips: Trip[];
  count: number;
}

export interface TicketAssistantResponse {
  answer: string;
  suggestions: string[];
  provider: 'openai' | 'fallback';
  ticket: {
    reference: string;
    status: string;
    passenger: string;
    seat: string;
    company: string;
    departure_city: string;
    arrival_city: string;
    travel_date: string | null;
    departure_time: string;
    arrival_time: string;
    price_fcfa: number;
  };
}

export interface SmartNotification {
  booking_id: ApiId;
  type: string;
  title: string;
  message: string;
  departure_at: string;
}

export async function getCities(): Promise<City[]> {
  try {
    const response = await request<unknown>('/cities/', { authenticated: false });
    const cities = extractList<City>(response);
    if (cities) return cities;
    throw new Error('Réponse inattendue du serveur pour la liste des villes');
  } catch (error) {
    console.error('Erreur de récupération des villes:', error);
    throw error;
  }
}

export async function getPartnerCompanies(): Promise<PartnerCompany[]> {
  const response = await request<unknown>('/partners/', { authenticated: false });
  return extractList<PartnerCompany>(response) ?? [];
}

export async function getPartnerCompany(
  companyId: ApiId,
): Promise<PartnerCompany> {
  return request<PartnerCompany>(`/partners/${companyId}/`, { authenticated: false });
}

export async function ratePartnerCompany(
  companyId: ApiId,
  payload: { booking_id: ApiId; rating: number; comment: string },
): Promise<{
  id: ApiId;
  booking_id: ApiId;
  rating: number;
  comment: string;
  rating_average: number;
  review_count: number;
}> {
  return request(`/partners/${companyId}/reviews/`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function naturalTripSearch(query: string): Promise<AISearchResponse> {
  return request<AISearchResponse>('/ai/search/', {
    method: 'POST',
    body: JSON.stringify({ query }),
  });
}

export async function getAIRecommendations(departureCity?: string): Promise<Trip[]> {
  const query = departureCity
    ? `?departure_city=${encodeURIComponent(departureCity)}`
    : '';
  const response = await request<{ trips: Trip[] }>(`/ai/recommendations/${query}`);
  return Array.isArray(response?.trips) ? response.trips : [];
}

export async function askTicketAssistant(
  bookingId: ApiId,
  question: string
): Promise<TicketAssistantResponse> {
  return request<TicketAssistantResponse>(`/ai/tickets/${bookingId}/assistant/`, {
    method: 'POST',
    body: JSON.stringify({ question }),
  });
}

export async function getSmartNotifications(
  persist = false
): Promise<SmartNotification[]> {
  const response = await request<{ notifications: SmartNotification[] }>('/ai/notifications/', {
    method: persist ? 'POST' : 'GET',
  });
  return Array.isArray(response?.notifications) ? response.notifications : [];
}
