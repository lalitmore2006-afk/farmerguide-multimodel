import React, { useEffect } from 'react';
import toast from 'react-hot-toast';
import { FiGlobe } from 'react-icons/fi';
import { useAuthStore } from '../store/useAuthStore';
import { LANGUAGES, translate, useLanguage, useT } from '../i18n';

// App language selector. The choice applies at once to every page and to chat answers, and is saved
// to the user's profile (language_pref) so it follows them to other devices.
export const LanguageSwitcher = () => {
  const lang = useLanguage();
  const t = useT();
  const setLanguage = useAuthStore((s) => s.setLanguage);

  useEffect(() => {
    document.documentElement.setAttribute('lang', lang);
  }, [lang]);

  const handleChange = async (e) => {
    const next = e.target.value;
    const result = await setLanguage(next);
    if (result.success) {
      toast.success(translate(next, 'language.changed'));
    } else {
      toast.error(result.message || t('language.saveFailed'));
    }
  };

  return (
    <label
      title={t('language.label')}
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 'var(--space-1)',
        padding: '2px 4px 2px 10px',
        borderRadius: 'var(--radius-full)',
        backgroundColor: 'var(--bg-tertiary)',
        fontSize: 'var(--text-xs)',
        color: 'var(--text-secondary)',
      }}
    >
      <FiGlobe aria-hidden="true" />
      <select
        value={lang}
        onChange={handleChange}
        aria-label={t('language.label')}
        style={{
          background: 'transparent',
          border: 'none',
          color: 'var(--text-primary)',
          fontSize: 'var(--text-xs)',
          fontWeight: 600,
          cursor: 'pointer',
          padding: '4px 2px',
        }}
      >
        {LANGUAGES.map((l) => (
          <option key={l.code} value={l.code} style={{ color: '#111' }}>
            {l.label}
          </option>
        ))}
      </select>
    </label>
  );
};
