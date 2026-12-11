import { create } from 'zustand';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from './useFarmStore';

const getStoredUser = () => {
  try {
    const raw = localStorage.getItem('agrimind_user');
    if (raw && raw !== 'undefined' && raw !== 'null') {
      return JSON.parse(raw);
    }
  } catch {
    localStorage.removeItem('agrimind_user');
  }
  return null;
};

let languageRequest = 0; // sequence number of the latest setLanguage call

export const useAuthStore = create((set, get) => ({
  user: getStoredUser(),
  token: localStorage.getItem('agrimind_token') || null,
  isAuthenticated: !!localStorage.getItem('agrimind_token'),
  loading: false,
  error: null,
  // Language chosen before sign-in (login/register pages); signed-in users use user.language_pref.
  guestLanguage: localStorage.getItem('agrimind_lang') || 'en',

  // Change the app language: applied at once, saved to the profile (PATCH /auth/me) when signed in,
  // and undone if the server refuses it. Returns { success, message }.
  setLanguage: async (lang) => {
    localStorage.setItem('agrimind_lang', lang);
    const previous = get().user;
    if (!previous || !get().isAuthenticated) {
      set({ guestLanguage: lang });
      return { success: true };
    }
    const optimistic = { ...previous, language_pref: lang };
    localStorage.setItem('agrimind_user', JSON.stringify(optimistic));
    set({ user: optimistic, guestLanguage: lang });
    // Only the latest change may update the store: quick hi -> mr switches can finish out of order.
    const request = ++languageRequest;
    try {
      const response = await api.patch('/auth/me', { language_pref: lang });
      if (request === languageRequest && get().isAuthenticated) {
        localStorage.setItem('agrimind_user', JSON.stringify(response.data));
        set({ user: response.data });
      }
      return { success: true };
    } catch (err) {
      // After a 401 the session is gone (api.js cleared it): nothing to restore.
      if (request === languageRequest && err?.response?.status !== 401) {
        localStorage.setItem('agrimind_user', JSON.stringify(previous));
        set({ user: previous, guestLanguage: previous.language_pref || 'en' });
        localStorage.setItem('agrimind_lang', previous.language_pref || 'en');
      }
      return { success: false, message: getErrorMessage(err, 'Could not save the language.') };
    }
  },

  login: async (email, password) => {
    set({ loading: true, error: null });
    try {
      const response = await api.post('/auth/login', { email, password });
      const { access_token, user } = response.data;
      localStorage.setItem('agrimind_token', access_token);
      localStorage.setItem('agrimind_user', JSON.stringify(user));
      set({ token: access_token, user, isAuthenticated: true, loading: false });
      return { success: true };
    } catch (err) {
      const message = getErrorMessage(err, 'Login failed. Please check your credentials.');
      set({ error: message, loading: false });
      return { success: false, message };
    }
  },

  register: async (userData) => {
    set({ loading: true, error: null });
    try {
      const response = await api.post('/auth/register', userData);
      const { access_token, user } = response.data;
      localStorage.setItem('agrimind_token', access_token);
      localStorage.setItem('agrimind_user', JSON.stringify(user));
      set({ token: access_token, user, isAuthenticated: true, loading: false });
      return { success: true };
    } catch (err) {
      const message = getErrorMessage(err, 'Registration failed. Please try again.');
      set({ error: message, loading: false });
      return { success: false, message };
    }
  },

  fetchProfile: async () => {
    try {
      const response = await api.get('/auth/me');
      localStorage.setItem('agrimind_user', JSON.stringify(response.data));
      set({ user: response.data });
    } catch (err) {
      console.error('Failed to fetch profile', err);
    }
  },

  logout: () => {
    localStorage.removeItem('agrimind_token');
    localStorage.removeItem('agrimind_user');
    useFarmStore.getState().reset();
    set({ user: null, token: null, isAuthenticated: false });
  },

  clearError: () => set({ error: null }),
}));
