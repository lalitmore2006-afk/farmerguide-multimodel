// Turns a failed request into a short plain-text message that is safe to pass to react-hot-toast
// or render in JSX. React cannot render plain objects, so a raw FastAPI 422 `detail` (a list of
// objects) shown directly crashes the page.
//
// - A string `detail` (the backend's HTTPException; contract 5 in .claude/rules/architecture.md)
//   is returned unchanged.
// - A list `detail` (FastAPI validation errors: [{ loc, msg, type, ... }]) becomes "Field: message"
//   parts, e.g. "Area acres: Input should be greater than or equal to 0".
// - Anything else (network error, timeout, empty or unexpected body) returns `fallback`.

import en from '../i18n/locales/en';
import hi from '../i18n/locales/hi';
import mr from '../i18n/locales/mr';

const DEFAULT_FALLBACK = en.errors.generic;

// Known English messages (sign-in errors from the server, which come before a translation is possible,
// and the fallbacks the stores pass in) shown in the app language from the hand-written dictionaries.
// Other server messages are translated by the api.js response interceptor.
const LOCALES = { hi, mr };
const KNOWN = new Map(Object.entries(en.errors).map(([key, text]) => [text, key]));
const currentLanguage = () => {
  try {
    const user = JSON.parse(localStorage.getItem('agrimind_user') || 'null');
    if (user?.language_pref) return user.language_pref;
  } catch {
    // fall through
  }
  return localStorage.getItem('agrimind_lang') || 'en';
};
const localize = (message) => {
  const key = KNOWN.get(message);
  const locale = LOCALES[currentLanguage()];
  return (key && locale?.errors?.[key]) || message;
};

// Show at most this many validation problems in one message; the rest are only counted.
const MAX_ISSUES = 3;

// `loc` entries that say where a value came from rather than which field it was.
const LOCATION_PARTS = new Set(['body', 'query', 'path', 'header', 'cookie']);

const fieldLabel = (loc) => {
  if (!Array.isArray(loc)) return '';
  const field = [...loc].reverse().find((part) => typeof part === 'string' && !LOCATION_PARTS.has(part));
  const words = field ? field.replace(/[_-]+/g, ' ').trim() : '';
  return words ? words[0].toUpperCase() + words.slice(1) : '';
};

const describeIssue = (issue) => {
  if (typeof issue === 'string') return issue.trim();
  if (!issue || typeof issue !== 'object' || typeof issue.msg !== 'string') return '';
  // Pydantic prefixes messages from custom validators, e.g. "Value error, <message>".
  const msg = issue.msg.replace(/^(Value error|Assertion failed),\s*/, '').trim();
  if (!msg) return '';
  const label = fieldLabel(issue.loc);
  return label ? `${label}: ${msg}` : msg;
};

export const getErrorMessage = (err, fallback = DEFAULT_FALLBACK) => localize(describeError(err, fallback));

const describeError = (err, fallback) => {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail.trim() ? detail : fallback;

  let issues = [];
  if (Array.isArray(detail)) issues = detail;
  else if (detail && typeof detail === 'object') issues = [detail];

  const messages = [...new Set(issues.map(describeIssue).filter(Boolean))];
  if (messages.length === 0) return fallback;

  const shown = messages.slice(0, MAX_ISSUES).join('; ');
  const more = messages.length - MAX_ISSUES;
  return more > 0 ? `${shown} (and ${more} more)` : shown;
};
