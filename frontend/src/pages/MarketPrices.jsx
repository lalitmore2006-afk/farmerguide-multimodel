import React, { useEffect, useState } from 'react';
import { FiAlertTriangle, FiInfo, FiSearch, FiTrendingUp } from 'react-icons/fi';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';

// Daily mandi prices from GET /market/prices (Agmarknet via data.gov.in). Prices are shown exactly
// as reported, with their arrival date and source; nothing is estimated or forecast here.

const COMMON_COMMODITIES = ['Onion', 'Tomato', 'Potato', 'Wheat', 'Soyabean', 'Cotton', 'Maize', 'Paddy(Dhan)(Common)'];

const rupees = (value) =>
  value === null || value === undefined ? '—' : `₹${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;

const formatDate = (iso) => {
  if (!iso) return 'date not reported';
  const d = new Date(`${iso}T00:00:00`);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' });
};

const OFFICIAL_LINKS = (
  <>
    Check <a href="https://agmarknet.gov.in/" target="_blank" rel="noopener noreferrer">agmarknet.gov.in</a> or{' '}
    <a href="https://enam.gov.in/" target="_blank" rel="noopener noreferrer">enam.gov.in</a> for today&apos;s prices.
  </>
);

export const MarketPrices = () => {
  const { activeFarm, farms, fetchFarms } = useFarmStore();
  const [configured, setConfigured] = useState(null); // null while checking
  const [form, setForm] = useState({ commodity: '', state: '', district: '', market: '' });
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    let cancelled = false;
    api.get('/market/status')
      .then((res) => { if (!cancelled) setConfigured(Boolean(res.data?.configured)); })
      .catch(() => { if (!cancelled) setConfigured(false); });
    if (farms.length === 0) fetchFarms();
    return () => { cancelled = true; };
  }, [farms.length, fetchFarms]);

  useEffect(() => {
    // Start from the farm's state; the farmer can change or clear it.
    // eslint-disable-next-line react-hooks/set-state-in-effect -- prefill once the farm loads
    if (activeFarm?.state) setForm((f) => (f.state ? f : { ...f, state: activeFarm.state }));
  }, [activeFarm?.state]);

  const search = async (e) => {
    e.preventDefault();
    if (!form.commodity.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    const params = Object.fromEntries(Object.entries(form).map(([k, v]) => [k, v.trim()]).filter(([, v]) => v));
    try {
      const res = await api.get('/market/prices', { params });
      setResult(res.data);
    } catch (err) {
      setError(getErrorMessage(err, 'Could not load mandi prices. Please try again.'));
    } finally {
      setLoading(false);
    }
  };

  const field = (name, label, placeholder, extra = {}) => (
    <div className="input-group" style={{ minWidth: '160px', flex: 1 }}>
      <label className="input-label" htmlFor={`mp-${name}`}>{label}</label>
      <input id={`mp-${name}`} className="input" maxLength={60} placeholder={placeholder} value={form[name]}
        onChange={(e) => setForm({ ...form, [name]: e.target.value })} {...extra} />
    </div>
  );

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      <div>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800 }}>Mandi Prices</h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
          Wholesale prices reported by APMC markets to Agmarknet, in ₹ per quintal (100 kg).
        </p>
      </div>

      {configured === false && (
        <div className="card" role="status" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
          <FiInfo style={{ flexShrink: 0, marginTop: '3px' }} />
          <div>
            <p style={{ fontWeight: 600 }}>Live mandi prices are not set up on this server yet.</p>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>{OFFICIAL_LINKS}</p>
          </div>
        </div>
      )}

      <form className="card" onSubmit={search} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap', alignItems: 'flex-end' }}>
          {field('commodity', 'Commodity', 'e.g. Onion', { required: true, list: 'mp-commodities' })}
          <datalist id="mp-commodities">
            {COMMON_COMMODITIES.map((c) => <option key={c} value={c} />)}
          </datalist>
          {field('state', 'State (optional)', 'e.g. Maharashtra')}
          {field('district', 'District (optional)', 'e.g. Nashik')}
          {field('market', 'Market (optional)', 'e.g. Lasalgaon')}
        </div>
        <div>
          <button type="submit" className="btn btn-primary" disabled={loading || configured === false || !form.commodity.trim()}>
            {loading ? <span className="spinner" /> : <><FiSearch /> Get prices</>}
          </button>
          {loading && (
            <span role="status" style={{ marginLeft: 'var(--space-3)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              Asking data.gov.in. The government service can take up to 30 seconds…
            </span>
          )}
        </div>
      </form>

      {error && (
        <div className="card" role="alert" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
          <FiAlertTriangle style={{ flexShrink: 0, marginTop: '3px' }} />
          <div>
            <p style={{ fontWeight: 600 }}>{error}</p>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>{OFFICIAL_LINKS}</p>
          </div>
        </div>
      )}

      {result?.status === 'no_data' && (
        <div className="card" role="status">
          <p style={{ fontWeight: 600 }}>{result.message}</p>
        </div>
      )}

      {result?.status === 'ok' && (
        <>
          <div className="card" style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-6)', alignItems: 'center' }}>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                <FiTrendingUp /> {result.filters?.commodity} · latest reported {formatDate(result.latest_arrival_date)}
              </p>
              <p style={{ fontSize: 'var(--text-lg)', fontWeight: 700, marginTop: '4px' }}>
                Modal price {rupees(result.summary?.lowest_modal_price)} – {rupees(result.summary?.highest_modal_price)}
              </p>
            </div>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>Median modal price</p>
              <p style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{rupees(result.summary?.median_modal_price)}</p>
            </div>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>Markets reporting that day</p>
              <p style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{result.summary?.markets_reporting}</p>
            </div>
          </div>

          <div className="card" style={{ overflowX: 'auto', padding: 0 }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'var(--text-sm)' }}>
              <thead>
                <tr style={{ textAlign: 'left', borderBottom: '1px solid var(--border-color, rgba(128,128,128,0.3))' }}>
                  {['Date', 'Market', 'District', 'Variety', 'Min', 'Max', 'Modal'].map((h) => (
                    <th key={h} scope="col" style={{ padding: 'var(--space-3)', whiteSpace: 'nowrap' }}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.records.map((r, i) => (
                  <tr key={`${r.market}-${r.variety}-${r.arrival_date}-${i}`} style={{ borderBottom: '1px solid var(--border-color, rgba(128,128,128,0.15))' }}>
                    <td style={{ padding: 'var(--space-3)', whiteSpace: 'nowrap' }}>{formatDate(r.arrival_date)}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{r.market || '—'}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{r.district || '—'}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{r.variety || '—'}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{rupees(r.min_price)}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{rupees(r.max_price)}</td>
                    <td style={{ padding: 'var(--space-3)', fontWeight: 700 }}>
                      {rupees(r.modal_price)}
                      {r.suspect && (
                        <span title="Looks like a data-entry error; left out of the price range" aria-label="possible data-entry error"> ⚠️</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {result.notes?.map((n) => <p key={n}>{n}</p>)}
            <p>Source: {result.source}. Unit: {result.unit}.{result.cached ? ' (cached)' : ''}</p>
          </div>
        </>
      )}
    </div>
  );
};
