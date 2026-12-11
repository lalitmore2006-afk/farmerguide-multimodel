// App language (English, Hindi, Marathi).
// - The language is the signed-in user's `language_pref` (saved on the server through PATCH /auth/me),
//   or, before sign-in, the choice kept in localStorage (`agrimind_lang`).
// - Fixed UI text: t('namespace.key', { var }) looks the key up in locales/<lang>.js, falling back to
//   English and then to the key itself.
// - Text that comes from the engines (advisories, notes, crop/disease names): useTx(texts) or <Tx>,
//   translated by the backend's verified translator; untranslatable text stays English.
import { useCallback, useEffect, useMemo, useState } from 'react';
import { useAuthStore } from '../store/useAuthStore';
import { cachedTranslation, translateText } from '../services/translate';
import en from './locales/en';
import hi from './locales/hi';
import mr from './locales/mr';

export const LANGUAGES = [
  { code: 'en', label: 'English', short: 'EN' },
  { code: 'hi', label: 'हिंदी', short: 'हि' },
  { code: 'mr', label: 'मराठी', short: 'म' },
];
// Page text lives in pages/<page>.js, each `export default { namespace, en: {...}, hi: {...}, mr: {...} }`,
// merged here under its namespace (t('chat.title') reads pages/chat.js, en.title).
const DICTIONARIES = { en: { ...en }, hi: { ...hi }, mr: { ...mr } };
const pageModules = import.meta.glob('./pages/*.js', { eager: true });
for (const mod of Object.values(pageModules)) {
  const page = mod.default;
  if (!page?.namespace) continue;
  for (const code of Object.keys(DICTIONARIES)) {
    DICTIONARIES[code][page.namespace] = page[code] || {};
  }
}
const CODES = new Set(LANGUAGES.map((l) => l.code));

export const normalizeLanguage = (lang) => (CODES.has(lang) ? lang : 'en');

/** The current language code (React hook). */
export function useLanguage() {
  const pref = useAuthStore((s) => s.user?.language_pref);
  const guest = useAuthStore((s) => s.guestLanguage);
  return normalizeLanguage(pref || guest);
}

function lookup(dict, key) {
  let node = dict;
  for (const part of key.split('.')) {
    if (node == null || typeof node !== 'object') return undefined;
    node = node[part];
  }
  return typeof node === 'string' ? node : undefined;
}

/** t(lang, key, vars) without a hook (for code outside components). */
export function translate(lang, key, vars) {
  const raw = lookup(DICTIONARIES[normalizeLanguage(lang)], key) ?? lookup(en, key) ?? key;
  if (!vars) return raw;
  return raw.replace(/\{(\w+)\}/g, (m, name) => (vars[name] !== undefined && vars[name] !== null ? String(vars[name]) : m));
}

/** Translation function for the current language. */
export function useT() {
  const lang = useLanguage();
  return useCallback((key, vars) => translate(lang, key, vars), [lang]);
}

/**
 * Engine text in the current language. Returns the texts in the same order: translated when the
 * translation is ready and verified, otherwise the original English.
 */
export function useTx(texts) {
  const lang = useLanguage();
  const list = useMemo(() => (Array.isArray(texts) ? texts : [texts]).map((t) => (t == null ? '' : String(t))), [texts]);
  const signature = list.join('\u0001');
  const [, setVersion] = useState(0);

  useEffect(() => {
    if (lang === 'en') return undefined;
    let active = true;
    const missing = list.filter((t) => t && cachedTranslation(t, lang) === undefined);
    if (missing.length === 0) return undefined;
    Promise.all(missing.map((t) => translateText(t, lang))).then(() => {
      if (active) setVersion((v) => v + 1);
    });
    return () => { active = false; };
    // signature stands for the list's content (a new array each render must not refetch).
    // eslint-disable-next-line react-hooks/exhaustive-deps -- list is represented by signature
  }, [signature, lang]);

  if (lang === 'en') return list;
  return list.map((t) => cachedTranslation(t, lang) || t);
}

/** <Tx>{engineText}</Tx>: one engine string in the current language. */
export function Tx({ children }) {
  const [out] = useTx(children == null ? '' : String(children));
  return out;
}
