import assert from 'node:assert/strict';
import { assertStagingLoadConfig } from './staging_guard.js';

assert.equal(
  assertStagingLoadConfig({
    baseUrl: 'https://staging.example/api/',
    acknowledgement: 'EVEX_STAGING_ONLY',
  }),
  'https://staging.example/api',
);
assert.throws(
  () => assertStagingLoadConfig({
    baseUrl: 'https://api.evex-tg.com',
    acknowledgement: 'EVEX_STAGING_ONLY',
  }),
  /production/,
);
assert.equal(
  assertStagingLoadConfig({
    baseUrl: 'https://staging.evex-tg.com',
    acknowledgement: 'EVEX_STAGING_ONLY',
  }),
  'https://staging.evex-tg.com',
);
assert.throws(
  () => assertStagingLoadConfig({
    baseUrl: 'https://staging.example',
    acknowledgement: 'EVEX_STAGING_ONLY',
    mutations: ['payment'],
  }),
  /LOAD_TEST_RUN_ID/,
);

console.log('staging_guard: OK');
