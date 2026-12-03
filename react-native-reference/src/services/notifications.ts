import Constants, { ExecutionEnvironment } from 'expo-constants';
import { Platform } from 'react-native';

// expo-notifications throws on import when running inside Expo Go on Android
// (SDK 53+ dropped support for it there). Only load the real module when
// we're not in that specific combo, and no-op everything otherwise so the
// rest of the app keeps working in Expo Go.
const isExpoGoAndroid =
  Constants.executionEnvironment === ExecutionEnvironment.StoreClient && Platform.OS === 'android';

type NotificationsModule = typeof import('expo-notifications');

const realPromise: Promise<NotificationsModule | null> = isExpoGoAndroid
  ? Promise.resolve(null)
  : import('expo-notifications');

export const notificationsAvailable = !isExpoGoAndroid;

export const AndroidImportance = { MAX: 5, DEFAULT: 3, MIN: 1, LOW: 2, HIGH: 4, UNKNOWN: -1000 };

export function setNotificationHandler(handler: Parameters<NotificationsModule['setNotificationHandler']>[0]) {
  void realPromise.then((real) => real?.setNotificationHandler(handler));
}

export async function setNotificationChannelAsync(
  ...args: Parameters<NotificationsModule['setNotificationChannelAsync']>
) {
  const real = await realPromise;
  if (!real) return null;
  return real.setNotificationChannelAsync(...args);
}

export async function getPermissionsAsync() {
  const real = await realPromise;
  if (!real) return { status: 'undetermined' } as Awaited<ReturnType<NotificationsModule['getPermissionsAsync']>>;
  return real.getPermissionsAsync();
}

export async function requestPermissionsAsync() {
  const real = await realPromise;
  if (!real) return { status: 'undetermined' } as Awaited<ReturnType<NotificationsModule['requestPermissionsAsync']>>;
  return real.requestPermissionsAsync();
}

export async function scheduleNotificationAsync(
  request: Parameters<NotificationsModule['scheduleNotificationAsync']>[0]
) {
  const real = await realPromise;
  if (!real) return null;
  return real.scheduleNotificationAsync(request);
}
