import axios from 'axios';

// No default Content-Type: Axios sends plain objects as JSON by itself, and a forced
// 'application/json' made it serialize FormData (photo uploads) as JSON, which the server rejects.
const api = axios.create({
  baseURL: '/api/v1',
});

// Attach JWT token to requests if present in localStorage
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('agrimind_token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => Promise.reject(error)
);

// The app language as stored by useAuthStore (profile preference, else the pre-sign-in choice).
const storedLanguage = () => {
  try {
    const user = JSON.parse(localStorage.getItem('agrimind_user') || 'null');
    if (user?.language_pref) return user.language_pref;
  } catch {
    // fall through to the guest choice
  }
  return localStorage.getItem('agrimind_lang') || 'en';
};

const ERROR_TRANSLATION_WAIT_MS = 4000;

// Server error messages (HTTPException `detail`, contract 5) are English: in Hindi/Marathi they are
// translated (verified server-side) before any page shows them; English is kept if that fails or is slow.
const translateDetail = async (error) => {
  const lang = storedLanguage();
  const data = error.response?.data;
  if (lang === 'en' || !data || typeof data.detail !== 'string' || error.config?.url?.startsWith('/i18n/')) return;
  try {
    const { translateText } = await import('./translate');
    const translated = await Promise.race([
      translateText(data.detail, lang),
      new Promise((resolve) => setTimeout(() => resolve(null), ERROR_TRANSLATION_WAIT_MS)),
    ]);
    if (translated) data.detail = translated;
  } catch {
    // keep the English detail
  }
};

// Response interceptor to handle token expiration or unauthorized responses
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('agrimind_token');
      localStorage.removeItem('agrimind_user');
      // Only redirect if not already on login or register
      if (!window.location.pathname.includes('/login') && !window.location.pathname.includes('/register')) {
        window.location.href = '/login';
      }
      return Promise.reject(error);
    }
    await translateDetail(error);
    return Promise.reject(error);
  }
);

export default api;
