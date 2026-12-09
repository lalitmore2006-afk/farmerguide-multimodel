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

export const useAuthStore = create((set) => ({
  user: getStoredUser(),
  token: localStorage.getItem('agrimind_token') || null,
  isAuthenticated: !!localStorage.getItem('agrimind_token'),
  loading: false,
  error: null,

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
