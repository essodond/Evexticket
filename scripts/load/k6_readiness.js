import http from 'k6/http';
import { check } from 'k6';

const baseUrl = (__ENV.BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '');

export const options = {
  stages: [
    { duration: '30s', target: Number(__ENV.TARGET_VUS || 100) },
    { duration: '2m', target: Number(__ENV.TARGET_VUS || 100) },
    { duration: '30s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1000'],
  },
};

export default function () {
  const response = http.get(`${baseUrl}/health/ready/`);
  check(response, { 'readiness is 200': (result) => result.status === 200 });
}
