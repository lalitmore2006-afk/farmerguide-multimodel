import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  FiAlertTriangle, FiCloudRain, FiCrosshair, FiDroplet, FiInfo, FiMapPin, FiRefreshCw, FiSun, FiThermometer, FiWind,
} from 'react-icons/fi';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';
import { Tx, useLanguage, useT } from '../i18n';

// Live forecast for a farm from GET /weather/forecast (Open-Meteo). Every number shown comes from
// the API response; a missing value is shown as "—", never estimated.

const fmt = (value, unit = '', digits = 1) =>
  value === null || value === undefined ? '—' : `${Number(value).toFixed(digits).replace(/\.0$/, '')}${unit}`;

const dayLabel = (isoDate, index, t, locale) => {
  if (index === 0) return t('weather.today');
  if (index === 1) return t('weather.tomorrow');
  const d = new Date(`${isoDate}T00:00:00`);
  return Number.isNaN(d.getTime()) ? isoDate : d.toLocaleDateString(locale, { weekday: 'short', day: 'numeric', month: 'short' });
};

const ADVISORY_STYLE = {
  warning: { badge: 'badge-danger', icon: <FiAlertTriangle /> },
  caution: { badge: 'badge-warning', icon: <FiAlertTriangle /> },
  info: { badge: 'badge-info', icon: <FiInfo /> },
};

const ADVISORY_TYPES = new Set(['spray', 'irrigation', 'heat', 'frost']);

const parseCoordinate = (text, limit) => {
  const value = Number.parseFloat(text);
  return Number.isFinite(value) && Math.abs(value) <= limit ? value : null;
};

export const WeatherPage = () => {
  const { farms, activeFarm, fetchFarms, setActiveFarm, updateFarm, loading: farmsLoading, error: farmsError } = useFarmStore();
  const t = useT();
  const locale = `${useLanguage()}-IN`;
  const [forecast, setForecast] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null); // { status, message }
  const [savingLocation, setSavingLocation] = useState(false);
  const [manual, setManual] = useState({ lat: '', lng: '' });
  // Only the latest request may update the page (switching farms while one is loading).
  const requestId = useRef(0);

  const loadForecast = useCallback(async (farmId) => {
    if (!farmId) return;
    const id = ++requestId.current;
    setLoading(true);
    setError(null);
    try {
      const res = await api.get('/weather/forecast', { params: { farm_id: farmId } });
      if (id !== requestId.current) return;
      setForecast(res.data);
    } catch (err) {
      if (id !== requestId.current) return;
      setForecast(null);
      setError({
        status: err.response?.status ?? null,
        // An empty fallback: the page shows its own translated message instead.
        message: getErrorMessage(err, ''),
      });
    } finally {
      if (id === requestId.current) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (farms.length === 0) fetchFarms();
  }, [farms.length, fetchFarms]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- reload when the selected farm changes
    if (activeFarm?.id) loadForecast(activeFarm.id);
  }, [activeFarm?.id, loadForecast]);

  const saveLocation = async (lat, lng) => {
    if (!activeFarm) return;
    setSavingLocation(true);
    // About 10 m precision is plenty for a farm; the forecast itself uses about 1 km.
    const res = await updateFarm(activeFarm.id, {
      location_lat: Math.round(lat * 1e4) / 1e4,
      location_lng: Math.round(lng * 1e4) / 1e4,
    });
    setSavingLocation(false);
    if (res.success) {
      toast.success(t('weather.locationSaved'));
      loadForecast(activeFarm.id);
    } else {
      toast.error(res.message);
    }
  };

  const useMyLocation = () => {
    if (!navigator.geolocation) {
      toast.error(t('weather.geoUnavailable'));
      return;
    }
    setSavingLocation(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => saveLocation(pos.coords.latitude, pos.coords.longitude),
      (geoErr) => {
        setSavingLocation(false);
        toast.error(geoErr.code === geoErr.PERMISSION_DENIED
          ? t('weather.geoDenied')
          : t('weather.geoFailed'));
      },
      { enableHighAccuracy: false, timeout: 15000, maximumAge: 600000 },
    );
  };

  const submitManual = (e) => {
    e.preventDefault();
    const lat = parseCoordinate(manual.lat, 90);
    const lng = parseCoordinate(manual.lng, 180);
    if (lat === null || lng === null) {
      toast.error(t('weather.coordsInvalid'));
      return;
    }
    saveLocation(lat, lng);
  };

  const needsLocation = error?.status === 409;

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-3)' }}>
        <div>
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800 }}>
            {t('weather.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
            {t('weather.intro')}
          </p>
        </div>
        <div style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          {farms.length > 1 && (
            <div className="input-group" style={{ minWidth: '200px' }}>
              <label className="input-label" htmlFor="weather-farm" style={{ fontSize: 'var(--text-xs)' }}>{t('weather.farm')}</label>
              <select
                id="weather-farm"
                className="input"
                value={activeFarm?.id || ''}
                onChange={(e) => setActiveFarm(farms.find((f) => f.id === e.target.value) || null)}
              >
                {farms.map((f) => <option key={f.id} value={f.id}>{f.name}</option>)}
              </select>
            </div>
          )}
          {activeFarm && (
            <button type="button" className="btn btn-secondary" onClick={() => loadForecast(activeFarm.id)} disabled={loading}>
              <FiRefreshCw /> {t('weather.refresh')}
            </button>
          )}
        </div>
      </div>

      {farms.length === 0 && !farmsLoading && !farmsError && (
        <div className="card" style={{ textAlign: 'center', padding: 'var(--space-8)' }}>
          <FiMapPin size={32} style={{ color: 'var(--text-secondary)' }} />
          <p style={{ marginTop: 'var(--space-3)' }}>{t('weather.noFarm')}</p>
          <Link to="/farm-setup" className="btn btn-primary" style={{ marginTop: 'var(--space-4)' }}>{t('weather.addFarm')}</Link>
        </div>
      )}

      {farmsError && farms.length === 0 && (
        <div className="card" role="alert">{farmsError}</div>
      )}

      {(loading || (farmsLoading && farms.length === 0)) && (
        <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
          <span className="spinner" /> {t('weather.loading')}
        </div>
      )}

      {needsLocation && (
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{t('weather.setLocation', { name: activeFarm?.name || t('weather.thisFarm') })}</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
              {t('weather.locationHelp')}
            </p>
          </div>
          <div>
            <button type="button" className="btn btn-primary" onClick={useMyLocation} disabled={savingLocation}>
              {savingLocation ? <span className="spinner" /> : <><FiCrosshair /> {t('weather.useMyLocation')}</>}
            </button>
          </div>
          <form onSubmit={submitManual} style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-end', flexWrap: 'wrap' }}>
            <div className="input-group">
              <label className="input-label" htmlFor="farm-lat">{t('weather.latitude')}</label>
              <input id="farm-lat" className="input" type="number" step="any" min="-90" max="90" placeholder={t('weather.eg', { value: '19.99' })}
                value={manual.lat} onChange={(e) => setManual({ ...manual, lat: e.target.value })} required />
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="farm-lng">{t('weather.longitude')}</label>
              <input id="farm-lng" className="input" type="number" step="any" min="-180" max="180" placeholder={t('weather.eg', { value: '73.79' })}
                value={manual.lng} onChange={(e) => setManual({ ...manual, lng: e.target.value })} required />
            </div>
            <button type="submit" className="btn btn-secondary" disabled={savingLocation}>{t('weather.saveLocation')}</button>
          </form>
        </div>
      )}

      {error && !needsLocation && !loading && (
        <div className="card" role="alert" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
          <FiAlertTriangle style={{ color: 'var(--color-warning, #d97706)', flexShrink: 0, marginTop: '3px' }} />
          <div>
            <p style={{ fontWeight: 600 }}>{error.message ? <Tx>{error.message}</Tx> : t('weather.loadFailed')}</p>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
              {t('weather.imdNote')}
            </p>
          </div>
        </div>
      )}

      {forecast && !loading && (
        <>
          <div className="card" style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-6)', alignItems: 'center' }}>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                <FiMapPin /> {forecast.farm_name} · {t('weather.now')}{forecast.current?.time ? ` (${forecast.current.time.replace('T', ' ')})` : ''}
              </p>
              <p style={{ fontSize: 'var(--text-3xl, 2rem)', fontWeight: 800, marginTop: '4px' }}>
                <FiThermometer /> {fmt(forecast.current?.temperature_c, ' °C')}
              </p>
            </div>
            <Stat icon={<FiDroplet />} label={t('weather.humidity')} value={fmt(forecast.current?.humidity_pct, '%', 0)} />
            <Stat icon={<FiCloudRain />} label={t('weather.rainNow')} value={fmt(forecast.current?.rain_mm, ' mm')} />
            <Stat icon={<FiWind />} label={t('weather.wind')} value={fmt(forecast.current?.wind_kmh, ' km/h')} />
          </div>

          {forecast.advisories?.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{t('weather.advisories')}</h2>
              {forecast.advisories.map((a, i) => {
                const style = ADVISORY_STYLE[a.level] || ADVISORY_STYLE.info;
                return (
                  <div key={`${a.type}-${a.date}-${i}`} className="card" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
                    <span className={`badge ${style.badge}`} style={{ flexShrink: 0 }}>{style.icon} {ADVISORY_TYPES.has(a.type) ? t(`weather.advisoryType.${a.type}`) : a.type}</span>
                    <p style={{ fontSize: 'var(--text-sm)' }}><Tx>{a.message}</Tx></p>
                  </div>
                );
              })}
            </div>
          )}

          <div>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700, marginBottom: 'var(--space-3)' }}>
              {t('weather.dayForecast', { count: forecast.daily?.length })}
            </h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 'var(--space-3)' }}>
              {forecast.daily?.map((d, i) => (
                <div key={d.date} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: 'var(--text-sm)' }}>
                  <strong>{dayLabel(d.date, i, t, locale)}</strong>
                  <span><FiSun /> {fmt(d.t_max_c, '°')} / {fmt(d.t_min_c, '°C')}</span>
                  <span><FiCloudRain /> {fmt(d.rain_mm, ' mm')} · {t('weather.chance', { value: fmt(d.rain_probability_pct, '%', 0) })}</span>
                  <span><FiWind /> {t('weather.upTo', { value: fmt(d.wind_max_kmh, ' km/h') })}</span>
                  <span title={t('weather.et0Help')}>
                    <FiDroplet /> ET₀ {fmt(d.et0_mm, ' mm')}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {forecast.notes?.map((n) => <p key={n}><Tx>{n}</Tx></p>)}
            <p>
              <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">{forecast.attribution}</a>
              {forecast.fetched_at ? ` · ${t('weather.fetched', { time: new Date(forecast.fetched_at).toLocaleString(locale) })}` : ''}
              {forecast.cached ? ` ${t('weather.cached')}` : ''}
            </p>
          </div>
        </>
      )}
    </div>
  );
};

const Stat = ({ icon, label, value }) => (
  <div>
    <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{icon} {label}</p>
    <p style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{value}</p>
  </div>
);
