import React from 'react';
import { FiAlertTriangle, FiRefreshCw, FiHome } from 'react-icons/fi';
import { useAuthStore } from '../store/useAuthStore';
import { translate } from '../i18n';

// Last-resort guard for errors thrown while rendering (for example an object passed where text is
// expected). Without it React unmounts the whole app and the user is left with a blank page.
// React 19 already logs caught errors with console.error, so this only swaps in a fallback.
// Error boundaries must be class components; React has no hook equivalent.
export class ErrorBoundary extends React.Component {
  state = { hasError: false };

  static getDerivedStateFromError() {
    return { hasError: true };
  }

  render() {
    if (!this.state.hasError) return this.props.children;

    // A class component cannot use the i18n hooks; read the current language from the store.
    const { user, guestLanguage } = useAuthStore.getState();
    const lang = user?.language_pref || guestLanguage;
    const t = (key) => translate(lang, key);

    // Full page loads on purpose: they reset all app state. "Home" helps when the
    // current page fails every time it is opened.
    return (
      <div style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 'var(--space-6)',
        backgroundColor: 'var(--bg-primary)',
      }}>
        <div role="alert" className="card" style={{ width: '100%', maxWidth: '440px', padding: 'var(--space-8)', textAlign: 'center' }}>
          <FiAlertTriangle
            aria-hidden="true"
            style={{ display: 'block', margin: '0 auto var(--space-3)', fontSize: '2rem', color: 'var(--accent-500)' }}
          />
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-xl)', fontWeight: 800, marginBottom: 'var(--space-2)' }}>
            {t('nav.error.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-6)' }}>
            {t('nav.error.body')}
          </p>
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 'var(--space-3)' }}>
            <button type="button" className="btn btn-primary" onClick={() => window.location.reload()}>
              <FiRefreshCw aria-hidden="true" /> {t('nav.error.reload')}
            </button>
            <button type="button" className="btn btn-secondary" onClick={() => window.location.assign('/')}>
              <FiHome aria-hidden="true" /> {t('nav.error.home')}
            </button>
          </div>
        </div>
      </div>
    );
  }
}
