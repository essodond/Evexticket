import { BoardingZone, StationDestination, TripStop } from '../types';

interface StationPayload {
  trip_info?: StationPayload;
  trip_details?: StationPayload;
  departure_station?: StationDestination;
  departure_city_name?: string;
  from?: string;
  stops?: TripStop[];
  origin_stop?: string | number;
  origin_stop_id?: string | number;
}

const finiteCoordinate = (value: unknown) => {
  const parsed = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : null;
};

export function distanceBetweenCoordinatesKm(
  from: { latitude: number; longitude: number },
  to: { latitude: number; longitude: number },
) {
  const earthRadius = 6371;
  const radians = (value: number) => (value * Math.PI) / 180;
  const latitudeDelta = radians(to.latitude - from.latitude);
  const longitudeDelta = radians(to.longitude - from.longitude);
  const firstLatitude = radians(from.latitude);
  const secondLatitude = radians(to.latitude);
  const value =
    Math.sin(latitudeDelta / 2) ** 2 +
    Math.cos(firstLatitude) *
      Math.cos(secondLatitude) *
      Math.sin(longitudeDelta / 2) ** 2;
  return earthRadius * 2 * Math.atan2(Math.sqrt(value), Math.sqrt(1 - value));
}

const stationFromZone = (
  zone: BoardingZone | undefined,
  fallbackCity: string,
): StationDestination | null => {
  if (!zone) return null;
  const latitude = finiteCoordinate(zone.latitude);
  const longitude = finiteCoordinate(zone.longitude);
  if (latitude === null || longitude === null) return null;

  return {
    id: String(zone.id),
    name: zone.name,
    address: zone.description || zone.location || '',
    city_name: zone.city_name || fallbackCity,
    latitude,
    longitude,
    source: 'boarding_zone',
  };
};

export function findDepartureStation(value: unknown): StationDestination | null {
  const payload = (value && typeof value === 'object' ? value : {}) as StationPayload;
  const tripInfo = payload?.trip_info || payload?.trip_details || payload || {};
  const direct = tripInfo.departure_station || payload?.departure_station;
  if (direct) {
    const latitude = finiteCoordinate(direct.latitude);
    const longitude = finiteCoordinate(direct.longitude);
    if (latitude !== null && longitude !== null) {
      return {
        id: direct.id ? String(direct.id) : undefined,
        name: direct.name || 'Gare de départ',
        address: direct.address || '',
        city_name:
          direct.city_name ||
          tripInfo.departure_city_name ||
          payload?.departure_city_name ||
          'Ville de départ',
        latitude,
        longitude,
        source: direct.source || 'agency',
      };
    }
  }

  const stops: TripStop[] = payload?.stops || tripInfo?.stops || [];
  const originStopId = String(payload?.origin_stop || payload?.origin_stop_id || '');
  const departureCity =
    tripInfo.departure_city_name || payload?.departure_city_name || payload?.from || '';
  const origin =
    stops.find((stop) => originStopId && String(stop.id) === originStopId) ||
    stops.find((stop) => stop.city_name === departureCity) ||
    stops[0];
  if (!origin) return null;

  const zone = origin.boarding_zones?.find(
    (item) =>
      finiteCoordinate(item.latitude) !== null &&
      finiteCoordinate(item.longitude) !== null,
  );
  return stationFromZone(zone, origin.city_name || departureCity);
}
