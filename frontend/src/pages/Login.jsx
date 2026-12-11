import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '../store/useAuthStore';
import toast from 'react-hot-toast';
import { RiPlantLine } from 'react-icons/ri';
import { FiLock, FiMail, FiArrowRight } from 'react-icons/fi';
import { LanguageSwitcher } from '../components/LanguageSwitcher';
import { useT } from '../i18n';

export const Login = () => {
  const t = useT();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const { login, loading, error, clearError } = useAuthStore();
  const navigate = useNavigate();
  const location = useLocation();

  const from = location.state?.from?.pathname || '/';

  const handleSubmit = async (e) => {
    e.preventDefault();
    clearError();

    if (!email || !password) {
      toast.error(t('auth.login.fillBoth'));
      return;
    }

    const res = await login(email, password);
    if (res.success) {
      toast.success(t('auth.login.welcome'));
      navigate(from, { replace: true });
    } else {
      toast.error(res.message);
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: 'var(--space-6)',
      background: 'radial-gradient(circle at 50% 20%, rgba(34, 197, 94, 0.08) 0%, transparent 60%), var(--bg-primary)',
    }}>
      <div className="card card-glass animate-scale-in" style={{
        width: '100%',
        maxWidth: '440px',
        padding: 'var(--space-8)',
      }}>
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 'var(--space-3)' }}>
          <LanguageSwitcher />
        </div>

        {/* Header */}
        <div style={{ textAlign: 'center', marginBottom: 'var(--space-6)' }}>
          <div style={{
            width: '52px',
            height: '52px',
            borderRadius: 'var(--radius-xl)',
            background: 'linear-gradient(135deg, var(--primary-500), var(--primary-700))',
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontSize: '1.8rem',
            marginBottom: 'var(--space-3)',
            boxShadow: 'var(--shadow-glow)',
          }}>
            <RiPlantLine />
          </div>
          <h1 style={{
            fontFamily: 'var(--font-display)',
            fontSize: 'var(--text-2xl)',
            fontWeight: 800,
            marginBottom: 'var(--space-1)',
          }}>
            {t('auth.login.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
            {t('auth.login.subtitle')}
          </p>
        </div>

        {error && (
          <div style={{
            padding: 'var(--space-3)',
            backgroundColor: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid var(--danger-500)',
            borderRadius: 'var(--radius-md)',
            color: 'var(--danger-500)',
            fontSize: 'var(--text-sm)',
            marginBottom: 'var(--space-4)',
          }}>
            {error}
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="input-group">
            <label className="input-label" htmlFor="email">{t('auth.email')}</label>
            <div style={{ position: 'relative' }}>
              <input
                id="email"
                type="email"
                className="input"
                placeholder="farmer@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                autoComplete="email"
                required
                style={{ paddingLeft: 'var(--space-10)' }}
              />
              <FiMail style={{
                position: 'absolute',
                left: 'var(--space-4)',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-tertiary)',
              }} />
            </div>
          </div>

          <div className="input-group">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <label className="input-label" htmlFor="password">{t('auth.password')}</label>
            </div>
            <div style={{ position: 'relative' }}>
              <input
                id="password"
                type="password"
                className="input"
                placeholder="••••••••"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                required
                style={{ paddingLeft: 'var(--space-10)' }}
              />
              <FiLock style={{
                position: 'absolute',
                left: 'var(--space-4)',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-tertiary)',
              }} />
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-lg"
            disabled={loading}
            style={{ width: '100%', marginTop: 'var(--space-2)' }}
          >
            {loading ? (
              <span className="spinner" />
            ) : (
              <>
                <span>{t('auth.signIn')}</span>
                <FiArrowRight />
              </>
            )}
          </button>

          <button
            type="button"
            onClick={async () => {
              setEmail('farmer_test@agrimind.ai');
              setPassword('strongpassword123');
              const res = await login('farmer_test@agrimind.ai', 'strongpassword123');
              if (res.success) {
                toast.success(t('auth.login.demoWelcome'));
                navigate(from, { replace: true });
              }
            }}
            className="btn btn-secondary"
            style={{ 
              width: '100%', 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center', 
              gap: 'var(--space-2)',
              backgroundColor: 'rgba(34, 197, 94, 0.1)',
              borderColor: 'var(--primary-500)',
              color: 'var(--primary-600)',
              fontWeight: 600
            }}
          >
            <span>{t('auth.login.demoButton')}</span>
          </button>
        </form>

        <div style={{
          marginTop: 'var(--space-6)',
          textAlign: 'center',
          fontSize: 'var(--text-sm)',
          color: 'var(--text-secondary)'
        }}>
          {t('auth.login.noAccount')}{' '}
          <Link to="/register" style={{ fontWeight: 600, color: 'var(--primary-500)' }}>
            {t('auth.login.registerLink')}
          </Link>
        </div>
      </div>
    </div>
  );
};
