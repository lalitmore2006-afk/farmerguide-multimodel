---
paths:
  - "frontend/**"
---

# Frontend

## Structure
- `src/main.jsx` mounts `App.jsx`, which defines all routes with React Router 7.
  - `/login` and `/register` are public. Everything else nests under `<ProtectedRoute><Layout/></ProtectedRoute>`; `Layout` renders the `Navbar` and `Sidebar` around an `<Outlet>`.
- Routes and their pages:

  | Route | Page |
  |---|---|
  | `/` | `Dashboard` |
  | `/chat` | `ChatPage` |
  | `/disease` | `DiseaseDetection` |
  | `/crop-planner` | `CropRecommendation` |
  | `/farm-setup` | `FarmSetup` |
  | `/treatment` | `TreatmentAdvisor` |
  | `/spray-planner` | `SprayPlanner` (`/treatment/registered-crops`, `/spray-plan`, `/mix-check`; shows only backend numbers, area/pH prefilled from the selected farm) |
  | `/growth-guide` | `GrowthGuide` |
  | `/soil-advisory` | `SoilAdvisory` |
  | `/weather` | `WeatherPage` (forecast for the selected farm; on 409 it lets the farmer save the farm location from the browser's geolocation or typed coordinates via `PATCH /farms/{id}`) |
  | `/market` | `MarketPrices` (`/market/status` and `/market/prices`; shows not-configured, no-data and error states with links to Agmarknet/eNAM) |

- New navigable pages need a route in `App.jsx` and an entry in `Sidebar.jsx`.

## Data & state
- All HTTP calls go through the default export of `src/services/api.js`, an Axios instance with base URL `/api/v1`. Use relative paths such as `api.post('/crop/recommend', ...)`, never absolute backend URLs.
  - In development, Vite proxies `/api` to `127.0.0.1:8000` (`vite.config.js`). No production API URL is configured.
  - Stored scan images (`image_url` = `/uploads/<uuid>.<ext>`) are private: render them with `components/AuthImage.jsx`, which fetches `/disease/images/<name>` with the token and shows an object URL. A plain `<img src="/uploads/…">` no longer works.
- Global state uses Zustand stores in `src/store/`:
  - `useAuthStore`: user, token, login, register and logout. It is backed by `localStorage`.
  - `useFarmStore`: the user's farms (`fetchFarms`, `createFarm`, `updateFarm`, `setActiveFarm`).

  Pages keep their own UI state in `useState`.
- Error pattern: read `err.response?.data?.detail` and show it with `react-hot-toast`.

## Conventions
- Components are function components with **named exports** (`export const ChatPage = () => {...}`), and `App.jsx` imports them by name. A few pages also have a default export.
- Icons come from `react-icons`. Do not add other icon or UI libraries.
- Styling is the CSS custom properties and classes in `src/index.css` (`--bg-card`, `--text-primary`, `--radius-lg` and so on), plus heavy inline `style={{...}}`. There is no CSS framework or CSS modules.
- The files are JavaScript (`.jsx`). `tsconfig.json` and the `typescript` dev dependency exist, but no `.ts` files and no type-check script do.
- `ChatPage.jsx` (~690 lines) and `SoilAdvisory.jsx` (~710 lines) are large single-file pages. Edit them surgically.

## Language (Phase: app language)
- `src/i18n/index.js`: `useLanguage()` (the signed-in user's `language_pref`, or `guestLanguage` before sign-in), `useT()` → `t('namespace.key', vars)`, `useTx(texts)` / `<Tx>` for English text from the backend (translated by `POST /i18n/translate`, verified server-side; cached in memory and localStorage `agrimind_tx_<lang>`; English shown until or unless a translation arrives).
- Fixed UI text: shared keys in `src/i18n/locales/{en,hi,mr}.js`; page text in `src/i18n/pages/<namespace>.js` (`{ namespace, en, hi, mr }`, merged by `import.meta.glob`). Every key must exist in all three languages. New UI text must go through `t()`.
- `components/LanguageSwitcher.jsx` (Navbar, Login, Register) calls `useAuthStore.setLanguage`, which applies the language at once and saves it with `PATCH /auth/me` (reverted if refused). Chat answers follow the saved preference server-side; messages sent to the API stay as typed (photo prompts are built in English).
- `services/api.js` sets no default Content-Type: a forced `application/json` made Axios serialize `FormData` as JSON and broke the chat photo upload.

## Backend contracts the UI depends on
- `ChatPage` renders `thought_process[]` (`stage`, `icon`, `detail`, `duration_ms`), `suggested_actions[]`, `latency_ms`, `intent_detected` and `models_used` from `POST /chat/message`.
- `DiseaseDetection` relies on `is_valid_leaf`. When it is false, the page shows a rejection banner and hides the treatment tables. It also renders the top candidate probabilities.

## Commands
`npm run dev`, `npm run build`, `npm run lint` (ESLint flat config with `react-hooks` and `react-refresh`; it must report zero findings), `npm run preview`. There is no test script.
- Feature pages are lazy-loaded in `App.jsx` (`lazyPage(name)` imports the page's named export) behind a `<Suspense>` around `Layout`'s `<Outlet>`. A new page that is lazy-loaded needs a named export matching its file name.
- `eslint-disable-next-line` is allowed only with a `-- reason`. The existing ones mark fetch-on-mount effects.
