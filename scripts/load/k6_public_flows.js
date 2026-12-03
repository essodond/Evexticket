import http from 'k6/http';
import { check } from 'k6';

const baseUrl = (__ENV.BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');
const target = Number(__ENV.TARGET_VUS || 100);

export const options = {
  stages: [
    { duration: '30s', target },
    { duration: '2m', target },
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    checks: ['rate>0.99'],
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1000'],
  },
};

export default function () {
  const responses = http.batch([
    ['GET', `${baseUrl}/health/ready/`],
    ['GET', `${baseUrl}/api/v1/cities/`],
    ['GET', `${baseUrl}/api/v1/partners/`],
    ['GET', `${baseUrl}/api/v1/scheduled_trips/`],
  ]);

  check(responses[0], { 'readiness is 200': (response) => response.status === 200 });
  check(responses[1], { 'cities are available': (response) => response.status === 200 });
  check(responses[2], { 'partners are available': (response) => response.status === 200 });
  check(responses[3], { 'scheduled trips are available': (response) => response.status === 200 });
}
