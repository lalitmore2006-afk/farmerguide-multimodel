import { create } from 'zustand';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';

export const useFarmStore = create((set, get) => ({
  farms: [],
  activeFarm: null,
  loading: false,
  error: null,

  fetchFarms: async () => {
    set({ loading: true, error: null });
    try {
      const response = await api.get('/farms/');
      const farms = response.data;
      set({
        farms,
        activeFarm: farms.length > 0 ? (get().activeFarm || farms[0]) : null,
        loading: false,
      });
      return farms;
    } catch (err) {
      set({ error: getErrorMessage(err, 'Failed to fetch farms'), loading: false });
      return [];
    }
  },

  createFarm: async (farmData) => {
    set({ loading: true, error: null });
    try {
      const response = await api.post('/farms/', farmData);
      const newFarm = response.data;
      const updatedFarms = [...get().farms, newFarm];
      set({
        farms: updatedFarms,
        activeFarm: newFarm,
        loading: false,
      });
      return { success: true, farm: newFarm };
    } catch (err) {
      const message = getErrorMessage(err, 'Failed to create farm');
      set({ error: message, loading: false });
      return { success: false, message };
    }
  },

  setActiveFarm: (farm) => {
    set({ activeFarm: farm });
  },
}));
