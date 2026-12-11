import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/useAuthStore';
import toast from 'react-hot-toast';
import { RiPlantLine } from 'react-icons/ri';
import { FiLock, FiMail, FiUser, FiPhone, FiArrowRight } from 'react-icons/fi';
import { LanguageSwitcher } from '../components/LanguageSwitcher';
import { useLanguage, useT } from '../i18n';

export const Register = () => {
  const t = useT();
  const lang = useLanguage();
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    password: '',
    phone: '',
    role: 'farmer',
  });
  const { register, loading, error, clearError } = useAuthStore();
  const navigate = useNavigate();

  const handleChange = (e) => {
    if (e.target.name === 'language_pref') {
      // The preferred language is the app language: switch the page to it at once.
      useAuthStore.getState().setLanguage(e.target.value);
      return;
    }
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    clearError();

    if (!formData.full_name || !formData.email || !formData.password) {
      toast.error(t('auth.register.fillRequired'));
      return;
    }

    const res = await register({ ...formData, language_pref: lang });
    if (res.success) {
      toast.success(t('auth.register.created'));
      navigate('/farm-setup'); // Guide new user to setup their farm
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
        maxWidth: '480px',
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
            {t('auth.register.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
            {t('auth.register.subtitle')}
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
            <label className="input-label" htmlFor="full_name">{t('auth.register.fullName')}</label>
            <div style={{ position: 'relative' }}>
              <input
                id="full_name"
                name="full_name"
                type="text"
                className="input"
                placeholder="Ramesh Patil"
                value={formData.full_name}
                onChange={handleChange}
                required
                style={{ paddingLeft: 'var(--space-10)' }}
              />
              <FiUser style={{
                position: 'absolute',
                left: 'var(--space-4)',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-tertiary)',
              }} />
            </div>
          </div>

          <div className="input-group">
            <label className="input-label" htmlFor="email">{t('auth.register.emailRequired')}</label>
            <div style={{ position: 'relative' }}>
              <input
                id="email"
                name="email"
                type="email"
                className="input"
                placeholder="ramesh@example.com"
                value={formData.email}
                onChange={handleChange}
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

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-3)' }}>
            <div className="input-group">
              <label className="input-label" htmlFor="phone">{t('auth.register.phone')}</label>
              <div style={{ position: 'relative' }}>
                <input
                  id="phone"
                  name="phone"
                  type="tel"
                  className="input"
                  placeholder="+91 98765 43210"
                  value={formData.phone}
                  onChange={handleChange}
                  style={{ paddingLeft: 'var(--space-10)' }}
                />
                <FiPhone style={{
                  position: 'absolute',
                  left: 'var(--space-4)',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  color: 'var(--text-tertiary)',
                }} />
              </div>
            </div>

            <div className="input-group">
              <label className="input-label" htmlFor="language_pref">{t('auth.register.language')}</label>
              <select
                id="language_pref"
                name="language_pref"
                className="input"
                value={lang}
                onChange={handleChange}
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी (Hindi)</option>
                <option value="mr">मराठी (Marathi)</option>
              </select>
            </div>
          </div>

          <div className="input-group">
            <label className="input-label" htmlFor="role">{t('auth.register.role')}</label>
            <select
              id="role"
              name="role"
              className="input"
              value={formData.role}
              onChange={handleChange}
            >
              <option value="farmer">{t('auth.register.roleFarmer')}</option>
              <option value="shop_owner">{t('auth.register.roleShop')}</option>
            </select>
          </div>

          <div className="input-group">
            <label className="input-label" htmlFor="password">{t('auth.register.passwordRequired')}</label>
            <div style={{ position: 'relative' }}>
              <input
                id="password"
                name="password"
                type="password"
                className="input"
                placeholder={t('auth.register.passwordPlaceholder')}
                value={formData.password}
                onChange={handleChange}
                required
                minLength={8}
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
                <span>{t('auth.register.createAccount')}</span>
                <FiArrowRight />
              </>
            )}
          </button>
        </form>

        <div style={{
          marginTop: 'var(--space-6)',
          textAlign: 'center',
          fontSize: 'var(--text-sm)',
          color: 'var(--text-secondary)'
        }}>
          {t('auth.register.haveAccount')}{' '}
          <Link to="/login" style={{ fontWeight: 600, color: 'var(--primary-500)' }}>
            {t('auth.signIn')}
          </Link>
        </div>
      </div>
    </div>
  );
};
