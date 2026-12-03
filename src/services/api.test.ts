import { beforeEach, describe, expect, it } from 'vitest';
import apiService from './api';

describe('API authentication storage', () => {
  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
  });

  it('keeps the token in the browser session and removes legacy persistence', () => {
    localStorage.setItem('authToken', 'legacy-token');

    apiService.setAuthToken('session-token');

    expect(sessionStorage.getItem('authToken')).toBe('session-token');
    expect(localStorage.getItem('authToken')).toBeNull();
  });

  it('clears the session token on logout', () => {
    sessionStorage.setItem('authToken', 'session-token');

    apiService.setAuthToken(null);

    expect(sessionStorage.getItem('authToken')).toBeNull();
  });
});
