import crypto from 'k6/crypto';
import exec from 'k6/execution';
import http from 'k6/http';
import { check } from 'k6';

import { assertStagingLoadConfig } from './staging_guard.js';

const enabled = {
  reservation: __ENV.ENABLE_RESERVATION_LOAD === 'true',
  payment: __ENV.ENABLE_PAYMENT_LOAD === 'true',
  webhook: __ENV.ENABLE_WEBHOOK_LOAD === 'true',
  qr: __ENV.ENABLE_QR_LOAD === 'true',
};
const mutations = Object.entries(enabled).filter(([, value]) => value).map(([name]) => name);
const baseUrl = assertStagingLoadConfig({
  baseUrl: __ENV.BASE_URL,
  acknowledgement: __ENV.LOAD_TEST_ACK,
  mutations,
  runId: __ENV.LOAD_TEST_RUN_ID,
});
const apiUrl = `${baseUrl}/api/v1`;
const authToken = required('AUTH_TOKEN');
const runId = __ENV.LOAD_TEST_RUN_ID || 'read-only';
const readVus = Number(__ENV.READ_VUS || 50);
const mutationVus = Number(__ENV.MUTATION_VUS || 5);

function required(name) {
  const value = String(__ENV[name] || '').trim();
  if (!value) throw new Error(`${name} est obligatoire.`);
  return value;
}

function jsonArray(name) {
  const value = JSON.parse(required(name));
  if (!Array.isArray(value) || value.length < mutationVus) {
    throw new Error(`${name} doit contenir au moins MUTATION_VUS éléments.`);
  }
  return value;
}

const bookingTripId = enabled.reservation ? required('BOOKING_TRIP_ID') : '';
const paymentTripId = enabled.payment ? required('PAYMENT_TRIP_ID') : '';
const paymentPrice = enabled.payment ? Number(required('PAYMENT_PRICE_XOF')) : 0;
const webhookSecret = enabled.webhook ? required('QOSPAY_WEBHOOK_SECRET') : '';
const webhookReferences = enabled.webhook ? jsonArray('WEBHOOK_REFERENCES_JSON') : [];
const qrPayloads = enabled.qr ? jsonArray('QR_PAYLOADS_JSON') : [];
const guichetToken = enabled.qr ? required('GUICHET_TOKEN') : '';

const scenarios = {
  authenticated_reads: {
    executor: 'ramping-vus',
    exec: 'authenticatedReads',
    startVUs: 0,
    stages: [
      { duration: '30s', target: readVus },
      { duration: __ENV.READ_DURATION || '2m', target: readVus },
      { duration: '30s', target: 0 },
    ],
  },
};

for (const [name, isEnabled] of Object.entries(enabled)) {
  if (isEnabled) {
    scenarios[name] = {
      executor: 'per-vu-iterations',
      exec: name,
      vus: mutationVus,
      iterations: 1,
      maxDuration: '2m',
    };
  }
}

export const options = {
  scenarios,
  thresholds: {
    checks: ['rate>0.99'],
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1000'],
  },
};

function headers(token = authToken) {
  return {
    headers: {
      Authorization: `Token ${token}`,
      'Content-Type': 'application/json',
    },
  };
}

export function authenticatedReads() {
  const requests = [
    ['GET', `${apiUrl}/my-bookings/`, null, headers()],
    ['GET', `${apiUrl}/bookings/`, null, headers()],
  ];
  if (__ENV.COMPANY_ID) {
    requests.push([
      'GET',
      `${apiUrl}/companies/${__ENV.COMPANY_ID}/stats/`,
      null,
      headers(__ENV.COMPANY_TOKEN || authToken),
    ]);
  }
  const responses = http.batch(requests);
  check(responses, {
    'billets, réservations et statistiques répondent': (items) =>
      items.every((response) => response.status === 200),
  });
}

export function reservation() {
  const index = exec.scenario.iterationInTest;
  const seat = Number(__ENV.BOOKING_SEAT_START || 1) + index;
  const response = http.post(`${apiUrl}/bookings/`, JSON.stringify({
    scheduled_trip: bookingTripId,
    passenger_name: `Charge EVEX ${runId}-${index}`,
    passenger_email: `load+${runId}-${index}@example.test`,
    passenger_phone: '22890000000',
    seat_number: String(seat),
    origin_stop: null,
    destination_stop: null,
  }), headers());
  check(response, { 'réservation créée en attente': (result) => result.status === 201 });
}

export function payment() {
  const index = exec.scenario.iterationInTest;
  const seat = Number(__ENV.PAYMENT_SEAT_START || 101) + index;
  const response = http.post(`${apiUrl}/payment/initier/`, JSON.stringify({
    voyage_id: paymentTripId,
    numero_siege: String(seat),
    client_nom: `Paiement charge ${runId}-${index}`,
    client_telephone: __ENV.PAYMENT_PHONE || '90000000',
    montant_billet: paymentPrice,
    operateur: __ENV.PAYMENT_OPERATOR || 'flooz',
  }), headers());
  check(response, { 'paiement sandbox initié': (result) => result.status === 200 });
}

export function webhook() {
  const index = exec.scenario.iterationInTest;
  const body = JSON.stringify({ reference: webhookReferences[index], status: 'SUCCESS' });
  const timestamp = String(Math.floor(Date.now() / 1000));
  const eventId = `load-${runId}-${index}`;
  const signature = crypto.hmac('sha256', webhookSecret, `${timestamp}.${eventId}.${body}`, 'hex');
  const response = http.post(`${apiUrl}/payments/webhook/`, body, {
    headers: {
      'Content-Type': 'application/json',
      'X-QOS-Event-ID': eventId,
      'X-QOS-Timestamp': timestamp,
      'X-QOS-Signature': `sha256=${signature}`,
    },
  });
  check(response, { 'webhook signé traité': (result) => [200, 202].includes(result.status) });
}

export function qr() {
  const index = exec.scenario.iterationInTest;
  const response = http.post(`${apiUrl}/guichet/controle/scanner/`, JSON.stringify({
    qr_code_data: qrPayloads[index],
  }), headers(guichetToken));
  check(response, {
    'QR jetable contrôlé une seule fois': (result) =>
      result.status === 200 && result.json('resultat') === 'valide',
  });
}
