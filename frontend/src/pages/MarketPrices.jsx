import React, { useEffect, useState } from 'react';
import { FiAlertTriangle, FiInfo, FiSearch, FiTrendingUp } from 'react-icons/fi';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';
import { Tx, useLanguage, useT } from '../i18n';

// Daily mandi prices from GET /market/prices (Agmarknet via data.gov.in). Prices are shown exactly
// as reported, with their arrival date and source; nothing is estimated or forecast here.

const COMMON_COMMODITIES = ['Onion', 'Tomato', 'Potato', 'Wheat', 'Soyabean', 'Cotton', 'Maize', 'Paddy(Dhan)(Common)'];

const rupees = (value) =>
  value === null || value === undefined ? '—' : `₹${Number(value).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;

const formatDate = (iso, t, locale) => {
  if (!iso) return t('market.dateNotReported');
  const d = new Date(`${iso}T00:00:00`);
  return Number.isNaN(d.getTime()) ? iso : d.toLocaleDateString(locale, { day: 'numeric', month: 'short', year: 'numeric' });
};

const OfficialLinks = () => {
  const t = useT();
  return (
    <>
      {t('market.linksBefore')} <a href="https://agmarknet.gov.in/" target="_blank" rel="noopener noreferrer">agmarknet.gov.in</a> {t('market.linksOr')}{' '}
      <a href="https://enam.gov.in/" target="_blank" rel="noopener noreferrer">enam.gov.in</a> {t('market.linksAfter')}
    </>
  );
};

export const MarketPrices = () => {
  const { activeFarm, farms, fetchFarms } = useFarmStore();
  const t = useT();
  const locale = `${useLanguage()}-IN`;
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
      setError(getErrorMessage(err, t('market.loadFailed')));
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
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800 }}>{t('market.title')}</h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
          {t('market.intro')}
        </p>
      </div>

      {configured === false && (
        <div className="card" role="status" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
          <FiInfo style={{ flexShrink: 0, marginTop: '3px' }} />
          <div>
            <p style={{ fontWeight: 600 }}>{t('market.notConfigured')}</p>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}><OfficialLinks /></p>
          </div>
        </div>
      )}

      <form className="card" onSubmit={search} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap', alignItems: 'flex-end' }}>
          {field('commodity', t('market.commodity'), t('market.eg', { value: 'Onion' }), { required: true, list: 'mp-commodities' })}
          <datalist id="mp-commodities">
            {COMMON_COMMODITIES.map((c) => <option key={c} value={c} />)}
          </datalist>
          {field('state', t('market.stateOptional'), t('market.eg', { value: 'Maharashtra' }))}
          {field('district', t('market.districtOptional'), t('market.eg', { value: 'Nashik' }))}
          {field('market', t('market.marketOptional'), t('market.eg', { value: 'Lasalgaon' }))}
        </div>
        <div>
          <button type="submit" className="btn btn-primary" disabled={loading || configured === false || !form.commodity.trim()}>
            {loading ? <span className="spinner" /> : <><FiSearch /> {t('market.getPrices')}</>}
          </button>
          {loading && (
            <span role="status" style={{ marginLeft: 'var(--space-3)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              {t('market.waiting')}
            </span>
          )}
        </div>
      </form>

      {error && (
        <div className="card" role="alert" style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'flex-start' }}>
          <FiAlertTriangle style={{ flexShrink: 0, marginTop: '3px' }} />
          <div>
            <p style={{ fontWeight: 600 }}><Tx>{error}</Tx></p>
            <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}><OfficialLinks /></p>
          </div>
        </div>
      )}

      {result?.status === 'no_data' && (
        <div className="card" role="status">
          <p style={{ fontWeight: 600 }}><Tx>{result.message}</Tx></p>
        </div>
      )}

      {result?.status === 'ok' && (
        <>
          <div className="card" style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-6)', alignItems: 'center' }}>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                <FiTrendingUp /> {result.filters?.commodity} · {t('market.latestReported', { date: formatDate(result.latest_arrival_date, t, locale) })}
              </p>
              <p style={{ fontSize: 'var(--text-lg)', fontWeight: 700, marginTop: '4px' }}>
                {t('market.modalPrice')} {rupees(result.summary?.lowest_modal_price)} – {rupees(result.summary?.highest_modal_price)}
              </p>
            </div>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{t('market.medianModal')}</p>
              <p style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{rupees(result.summary?.median_modal_price)}</p>
            </div>
            <div>
              <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{t('market.marketsReporting')}</p>
              <p style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{result.summary?.markets_reporting}</p>
            </div>
          </div>

          <div className="card" style={{ overflowX: 'auto', padding: 0 }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: 'var(--text-sm)' }}>
              <thead>
                <tr style={{ textAlign: 'left', borderBottom: '1px solid var(--border-color, rgba(128,128,128,0.3))' }}>
                  {['date', 'market', 'district', 'variety', 'min', 'max', 'modal'].map((h) => (
                    <th key={h} scope="col" style={{ padding: 'var(--space-3)', whiteSpace: 'nowrap' }}>{t(`market.columns.${h}`)}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {result.records.map((r, i) => (
                  <tr key={`${r.market}-${r.variety}-${r.arrival_date}-${i}`} style={{ borderBottom: '1px solid var(--border-color, rgba(128,128,128,0.15))' }}>
                    <td style={{ padding: 'var(--space-3)', whiteSpace: 'nowrap' }}>{formatDate(r.arrival_date, t, locale)}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{r.market || '—'}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{r.district || '—'}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{r.variety || '—'}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{rupees(r.min_price)}</td>
                    <td style={{ padding: 'var(--space-3)' }}>{rupees(r.max_price)}</td>
                    <td style={{ padding: 'var(--space-3)', fontWeight: 700 }}>
                      {rupees(r.modal_price)}
                      {r.suspect && (
                        <span title={t('market.suspectTitle')} aria-label={t('market.suspectLabel')}> ⚠️</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
            {result.notes?.map((n) => <p key={n}><Tx>{n}</Tx></p>)}
            <p>{t('market.source', { source: result.source, unit: result.unit })}{result.cached ? ` ${t('market.cached')}` : ''}</p>
          </div>
        </>
      )}
    </div>
  );
};
