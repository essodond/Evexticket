const PRODUCTION_HOST = /\/\/(?:(?:www|api)\.)?evex-tg\.com(?::|\/|$)/i;

export function assertStagingLoadConfig({ baseUrl, acknowledgement, mutations = [], runId }) {
  const normalizedUrl = String(baseUrl || '').trim().replace(/\/$/, '');
  if (!/^https?:\/\//i.test(normalizedUrl)) {
    throw new Error('BASE_URL doit être une URL HTTP(S) explicite de préproduction.');
  }
  if (PRODUCTION_HOST.test(normalizedUrl)) {
    throw new Error('Les tests de charge EVEX sont interdits sur la production.');
  }
  if (acknowledgement !== 'EVEX_STAGING_ONLY') {
    throw new Error('LOAD_TEST_ACK=EVEX_STAGING_ONLY est obligatoire.');
  }
  if (mutations.length > 0 && !String(runId || '').trim()) {
    throw new Error('LOAD_TEST_RUN_ID est obligatoire pour les scénarios mutatifs.');
  }
  return normalizedUrl;
}
