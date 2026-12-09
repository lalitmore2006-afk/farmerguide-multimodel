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
      // Keep the selection only if it is still one of this user's farms (a farm deleted elsewhere,
      // or another user's farm after a logout in the same tab, would make every chat message a 404).
      const selectedId = get().activeFarm?.id;
      set({
        farms,
        activeFarm: farms.find((f) => f.id === selectedId) || farms[0] || null,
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

  // Partial update (PATCH /farms/{id}): only the fields in `changes` are sent.
  updateFarm: async (farmId, changes) => {
    try {
      const response = await api.patch(`/farms/${farmId}`, changes);
      const updated = response.data;
      set({
        farms: get().farms.map((f) => (f.id === updated.id ? updated : f)),
        activeFarm: get().activeFarm?.id === updated.id ? updated : get().activeFarm,
      });
      return { success: true, farm: updated };
    } catch (err) {
      return { success: false, message: getErrorMessage(err, 'Failed to update farm') };
    }
  },

  setActiveFarm: (farm) => {
    set({ activeFarm: farm });
  },

  // Called on logout so the next user in this tab never inherits the previous user's farms.
  reset: () => {
    set({ farms: [], activeFarm: null, loading: false, error: null });
  },
}));
