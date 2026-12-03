module.exports = ({ config }) => {
  const rawApiBaseUrl =
    process.env.EXPO_PUBLIC_API_BASE_URL ||
    config.extra?.EXPO_PUBLIC_API_BASE_URL ||
    'https://api.evex-tg.com/api/v1';
  const cleanApiBaseUrl = rawApiBaseUrl.replace(/\/$/, '');
  const apiBaseUrl = /\/api(?:\/v\d+)?$/.test(cleanApiBaseUrl)
    ? cleanApiBaseUrl
    : `${cleanApiBaseUrl}/api/v1`;
  const mobilePaymentsEnabled =
    process.env.EXPO_PUBLIC_MOBILE_PAYMENTS_ENABLED ||
    config.extra?.EXPO_PUBLIC_MOBILE_PAYMENTS_ENABLED ||
    'false';
  const googleMapsAndroidApiKey = process.env.GOOGLE_MAPS_ANDROID_API_KEY;

  return {
    ...config,
    plugins: [...(config.plugins || []), 'expo-secure-store'],
    extra: {
      ...config.extra,
      EXPO_PUBLIC_API_BASE_URL: apiBaseUrl,
      EXPO_PUBLIC_MOBILE_PAYMENTS_ENABLED: mobilePaymentsEnabled,
    },
    android: {
      ...config.android,
      ...(googleMapsAndroidApiKey
        ? {
            config: {
              ...config.android?.config,
              googleMaps: {
                apiKey: googleMapsAndroidApiKey,
              },
            },
          }
        : {}),
    },
  };
};
