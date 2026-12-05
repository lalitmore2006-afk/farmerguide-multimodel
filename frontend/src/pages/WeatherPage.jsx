import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import toast from 'react-hot-toast';
import {
  FiAlertTriangle, FiCloudRain, FiCrosshair, FiDroplet, FiInfo, FiMapPin, FiRefreshCw, FiSun, FiThermometer, FiWind,
} from 'react-icons/fi';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';

// Live forecast for a farm from GET /weather/forecast (Open-Meteo). Every number shown comes from
// the API response; a missing value is shown as "—", never estimated.

const fmt = (value, unit = '', digits = 1) =>
  value === null || value === undefined ? '—' : `${Number(value).toFixed(digits).replace(/\.0$/, '')}${unit}`;

const dayLabel = (isoDate, index) => {
  if (index === 0) return 'Today';
  if (index === 1) return 'Tomorrow';
  const d = new Date(`${isoDate}T00:00:00`);
  return Number.isNaN(d.getTime()) ? isoDate : d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' });
};

const ADVISORY_STYLE = {
  warning: { badge: 'badge-danger', icon: <FiAlertTriangle /> },
  caution: { badge: 'badge-warning', icon: <FiAlertTriangle /> },
  info: { badge: 'badge-info', icon: <FiInfo /> },
};

const ADVISORY_TITLE = { spray: 'Spraying', irrigation: 'Irrigation', heat: 'Heat', frost: 'Frost' };

const parseCoordinate = (text, limit) => {
  const value = Number.parseFloat(text);
  return Number.isFinite(value) && Math.abs(value) <= limit ? value : null;
};

export const WeatherPage = () => {
  const { farms, activeFarm, fetchFarms, setActiveFarm, updateFarm, loading: farmsLoading, error: farmsError } = useFarmStore();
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
        message: getErrorMessage(err, 'Could not load the weather forecast. Please try again.'),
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
      toast.success('Farm location saved');
      loadForecast(activeFarm.id);
    } else {
      toast.error(res.message);
    }
  };

  const useMyLocation = () => {
    if (!navigator.geolocation) {
      toast.error('Location is not available in this browser. Enter the coordinates instead.');
      return;
    }
    setSavingLocation(true);
    navigator.geolocation.getCurrentPosition(
      (pos) => saveLocation(pos.coords.latitude, pos.coords.longitude),
      (geoErr) => {
        setSavingLocation(false);
        toast.error(geoErr.code === geoErr.PERMISSION_DENIED
          ? 'Location permission was denied. Enter the coordinates instead.'
          : 'Could not get your location. Enter the coordinates instead.');
      },
      { enableHighAccuracy: false, timeout: 15000, maximumAge: 600000 },
    );
  };

  const submitManual = (e) => {
    e.preventDefault();
    const lat = parseCoordinate(manual.lat, 90);
    const lng = parseCoordinate(manual.lng, 180);
    if (lat === null || lng === null) {
      toast.error('Enter a latitude between -90 and 90 and a longitude between -180 and 180.');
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
            Weather & Irrigation
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
            Live forecast for your farm, with spray, irrigation, heat and frost advisories worked out from the forecast numbers.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-end', flexWrap: 'wrap' }}>
          {farms.length > 1 && (
            <div className="input-group" style={{ minWidth: '200px' }}>
              <label className="input-label" htmlFor="weather-farm" style={{ fontSize: 'var(--text-xs)' }}>Farm</label>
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
              <FiRefreshCw /> Refresh
            </button>
          )}
        </div>
      </div>

      {farms.length === 0 && !farmsLoading && !farmsError && (
        <div className="card" style={{ textAlign: 'center', padding: 'var(--space-8)' }}>
          <FiMapPin size={32} style={{ color: 'var(--text-secondary)' }} />
          <p style={{ marginTop: 'var(--space-3)' }}>Add a farm first to see its weather.</p>
          <Link to="/farm-setup" className="btn btn-primary" style={{ marginTop: 'var(--space-4)' }}>Add a farm</Link>
        </div>
      )}

      {farmsError && farms.length === 0 && (
        <div className="card" role="alert">{farmsError}</div>
      )}

      {(loading || (farmsLoading && farms.length === 0)) && (
        <div className="card" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
          <span className="spinner" /> Loading the forecast…
        </div>
      )}

      {needsLocation && (
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>Set the location of {activeFarm?.name || 'this farm'}</h2>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
              The forecast needs the farm&apos;s location. Stand at the farm and use your phone&apos;s location, or enter the
              coordinates (for example from a map app). Only the farm&apos;s rounded location (about 1 km) is sent to the weather service.
            </p>
          </div>
          <div>
            <button type="button" className="btn btn-primary" onClick={useMyLocation} disabled={savingLocation}>
              {savingLocation ? <span className="spinner" /> : <><FiCrosshair /> Use my current location</>}
            </button>
          </div>
          <form onSubmit={submitManual} style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-end', flexWrap: 'wrap' }}>
            <div className="input-group">
              <label className="input-label" htmlFor="farm-lat">Latitude</label>
              <input id="farm-lat" className="input" type="number" step="any" min="-90" max="90" placeholder="e.g. 19.99"
                value={manual.lat} onChange={(e) => setManual({ ...manual, lat: e.target.value })} required />
            </div>
            <div className="input-group">
              <label className="input-label" htmlFor="farm-lng">Longitude</label>
              <input id="farm-lng" className="input" type="number" step="any" min="-180" max="180" placeholder="e.g. 73.79"
                value={manual.lng} onChange={(e) => setManual({ ...manual, lng: e.target.value })} required />
            </div>
            <button type="submit" className="btn btn-secondary" disabled={savingLocation}>Save location</button>
          </form>
        </div>
      )}

      {error && !needsLocation && !loading && (
        <div className="card" role="alert" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
          <FiAlertTriangle style={{ color: 'var(--color-warning, #d97706)', flexShrink: 0, marginTop: '3px' }} />
          <div>
            <p style={{ fontWeight: 600 }}>{error.message}</p>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
              For official forecasts and warnings, see the India Meteorological Department (mausam.imd.gov.in).
            </p>
          </div>
        </div>
      )}

      {forecast && !loading && (
        <>
          <div className="card" style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-6)', alignItems: 'center' }}>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                <FiMapPin /> {forecast.farm_name} · now{forecast.current?.time ? ` (${forecast.current.time.replace('T', ' ')})` : ''}
              </p>
              <p style={{ fontSize: 'var(--text-3xl, 2rem)', fontWeight: 800, marginTop: '4px' }}>
                <FiThermometer /> {fmt(forecast.current?.temperature_c, ' °C')}
              </p>
            </div>
            <Stat icon={<FiDroplet />} label="Humidity" value={fmt(forecast.current?.humidity_pct, '%', 0)} />
            <Stat icon={<FiCloudRain />} label="Rain now" value={fmt(forecast.current?.rain_mm, ' mm')} />
            <Stat icon={<FiWind />} label="Wind" value={fmt(forecast.current?.wind_kmh, ' km/h')} />
          </div>

          {forecast.advisories?.length > 0 && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>Field advisories</h2>
              {forecast.advisories.map((a, i) => {
                const style = ADVISORY_STYLE[a.level] || ADVISORY_STYLE.info;
                return (
                  <div key={`${a.type}-${a.date}-${i}`} className="card" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
                    <span className={`badge ${style.badge}`} style={{ flexShrink: 0 }}>{style.icon} {ADVISORY_TITLE[a.type] || a.type}</span>
                    <p style={{ fontSize: 'var(--text-sm)' }}>{a.message}</p>
                  </div>
                );
              })}
            </div>
          )}

          <div>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700, marginBottom: 'var(--space-3)' }}>
              {forecast.daily?.length}-day forecast
            </h2>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(150px, 1fr))', gap: 'var(--space-3)' }}>
              {forecast.daily?.map((d, i) => (
                <div key={d.date} className="card" style={{ display: 'flex', flexDirection: 'column', gap: '6px', fontSize: 'var(--text-sm)' }}>
                  <strong>{dayLabel(d.date, i)}</strong>
                  <span><FiSun /> {fmt(d.t_max_c, '°')} / {fmt(d.t_min_c, '°C')}</span>
                  <span><FiCloudRain /> {fmt(d.rain_mm, ' mm')} · {fmt(d.rain_probability_pct, '%', 0)} chance</span>
                  <span><FiWind /> up to {fmt(d.wind_max_kmh, ' km/h')}</span>
                  <span title="Reference evapotranspiration: water lost from a reference grass surface">
                    <FiDroplet /> ET₀ {fmt(d.et0_mm, ' mm')}
                  </span>
                </div>
              ))}
            </div>
          </div>

          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {forecast.notes?.map((n) => <p key={n}>{n}</p>)}
            <p>
              <a href="https://open-meteo.com/" target="_blank" rel="noopener noreferrer">{forecast.attribution}</a>
              {forecast.fetched_at ? ` · fetched ${new Date(forecast.fetched_at).toLocaleString('en-IN')}` : ''}
              {forecast.cached ? ' (cached)' : ''}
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
