// Turns a failed request into a short plain-text message that is safe to pass to react-hot-toast
// or render in JSX. React cannot render plain objects, so a raw FastAPI 422 `detail` (a list of
// objects) shown directly crashes the page.
//
// - A string `detail` (the backend's HTTPException; contract 5 in .claude/rules/architecture.md)
//   is returned unchanged.
// - A list `detail` (FastAPI validation errors: [{ loc, msg, type, ... }]) becomes "Field: message"
//   parts, e.g. "Area acres: Input should be greater than or equal to 0".
// - Anything else (network error, timeout, empty or unexpected body) returns `fallback`.

const DEFAULT_FALLBACK = 'Something went wrong. Please try again.';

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

export const getErrorMessage = (err, fallback = DEFAULT_FALLBACK) => {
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
