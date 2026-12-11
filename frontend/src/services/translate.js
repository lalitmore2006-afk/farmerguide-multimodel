// Translation of engine text (advisories, notes, crop and disease names) through POST /i18n/translate.
// The backend verifies every translation (numbers and chemical names unchanged); a text it could not
// translate safely comes back as null and the English is shown. Requests made in the same moment are
// batched, and results are cached in memory and in localStorage per language.
import api from './api';

const BATCH_SIZE = 60;
const MAX_TEXT_CHARS = 4000;
const STORAGE_PREFIX = 'agrimind_tx_';
const MAX_STORED = 3000;

const memory = { hi: new Map(), mr: new Map() };
const loaded = { hi: false, mr: false };
const inflight = new Map(); // `${lang}\u0000${text}` -> Promise<string|null>
let queue = []; // { lang, text, resolve }
let timer = null;

const hasLetters = (text) => /[A-Za-z]/.test(text);

function load(lang) {
  if (loaded[lang]) return;
  loaded[lang] = true;
  try {
    const raw = localStorage.getItem(STORAGE_PREFIX + lang);
    if (raw) {
      for (const [k, v] of JSON.parse(raw)) memory[lang].set(k, v);
    }
  } catch {
    localStorage.removeItem(STORAGE_PREFIX + lang);
  }
}

function save(lang) {
  try {
    const entries = Array.from(memory[lang].entries()).slice(-MAX_STORED);
    localStorage.setItem(STORAGE_PREFIX + lang, JSON.stringify(entries));
  } catch {
    // Storage full or unavailable: the memory cache still works for this visit.
  }
}

/** Cached translation, or undefined when it has not been fetched yet. */
export function cachedTranslation(text, lang) {
  if (lang === 'en' || !text || !hasLetters(text)) return text;
  if (!memory[lang]) return text;
  load(lang);
  return memory[lang].get(text);
}

async function flush() {
  timer = null;
  const items = queue;
  queue = [];
  const byLang = {};
  for (const item of items) (byLang[item.lang] ||= []).push(item);
  for (const [lang, list] of Object.entries(byLang)) {
    const texts = Array.from(new Set(list.map((i) => i.text)));
    for (let start = 0; start < texts.length; start += BATCH_SIZE) {
      const chunk = texts.slice(start, start + BATCH_SIZE);
      let results = [];
      try {
        const res = await api.post('/i18n/translate', { language: lang, texts: chunk });
        results = res.data?.translations || [];
      } catch {
        results = [];
      }
      let changed = false;
      chunk.forEach((text, idx) => {
        const value = typeof results[idx] === 'string' ? results[idx] : null;
        if (value) {
          memory[lang].set(text, value);
          changed = true;
        }
        list.filter((i) => i.text === text).forEach((i) => i.resolve(value));
      });
      if (changed) save(lang);
    }
  }
}

/** Promise of the translation of one text (null when it cannot be translated). */
export function translateText(text, lang) {
  if (lang === 'en' || !memory[lang] || !text || !hasLetters(text) || text.length > MAX_TEXT_CHARS) {
    return Promise.resolve(lang === 'en' ? text : null);
  }
  const cached = cachedTranslation(text, lang);
  if (cached !== undefined) return Promise.resolve(cached);
  const key = `${lang}\u0000${text}`;
  if (inflight.has(key)) return inflight.get(key);
  const promise = new Promise((resolve) => {
    queue.push({ lang, text, resolve });
    if (!timer) timer = setTimeout(flush, 40);
  }).finally(() => inflight.delete(key));
  inflight.set(key, promise);
  return promise;
}
