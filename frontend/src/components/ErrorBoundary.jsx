import React from 'react';
import { FiAlertTriangle, FiRefreshCw, FiHome } from 'react-icons/fi';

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
            Something went wrong
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-6)' }}>
            This page ran into an unexpected problem. Please reload to continue. Anything you already saved is safe.
          </p>
          <div style={{ display: 'flex', flexWrap: 'wrap', justifyContent: 'center', gap: 'var(--space-3)' }}>
            <button type="button" className="btn btn-primary" onClick={() => window.location.reload()}>
              <FiRefreshCw aria-hidden="true" /> Reload page
            </button>
            <button type="button" className="btn btn-secondary" onClick={() => window.location.assign('/')}>
              <FiHome aria-hidden="true" /> Go to home page
            </button>
          </div>
        </div>
      </div>
    );
  }
}
