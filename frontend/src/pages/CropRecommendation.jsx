import React, { useState, useEffect, useMemo } from 'react';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';
import toast from 'react-hot-toast';
import { 
  FiCompass, FiTrendingUp, FiDollarSign, FiDroplet, 
  FiSun, FiCloudRain, FiCheck, FiInfo, FiLayers, FiMapPin, FiBarChart2 
} from 'react-icons/fi';
import { RiSeedlingLine, RiPlantLine } from 'react-icons/ri';
import { useT, useTx } from '../i18n';

export const CropRecommendation = () => {
  const { activeFarm } = useFarmStore();
  const t = useT();

  const [formData, setFormData] = useState({
    nitrogen: 85,
    phosphorus: 48,
    potassium: 42,
    temperature: 24.5,
    humidity: 80.0,
    ph: 6.5,
    rainfall: 210.0,
  });
  const [areaAcres, setAreaAcres] = useState(activeFarm?.area_acres || 5.0);
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [catalog, setCatalog] = useState(null);
  const [showCatalog, setShowCatalog] = useState(false);

  // Auto-fill from active farm if available
  useEffect(() => {
    if (activeFarm) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- sync the form when the store's active farm changes
      setFormData(prev => ({
        ...prev,
        nitrogen: activeFarm.nitrogen ?? prev.nitrogen,
        phosphorus: activeFarm.phosphorus ?? prev.phosphorus,
        potassium: activeFarm.potassium ?? prev.potassium,
        ph: activeFarm.soil_ph ?? prev.ph,
      }));
      if (activeFarm.area_acres) {
        setAreaAcres(activeFarm.area_acres);
      }
    }
  }, [activeFarm]);

  // Load catalog for reference
  useEffect(() => {
    api.get('/crop/catalog')
      .then(res => setCatalog(res.data))
      .catch(err => console.error('Failed to load crop catalog', err));
  }, []);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({ ...prev, [name]: parseFloat(value) || 0 }));
  };

  const handleRecommend = async (e) => {
    if (e) e.preventDefault();
    setLoading(true);

    try {
      const res = await api.post(
        `/crop/recommend?top_k=4&area_acres=${areaAcres}`,
        formData
      );
      setResults(res.data);
      toast.success(t('cropPlanner.toastDone'));
    } catch (err) {
      toast.error(getErrorMessage(err, t('cropPlanner.toastFailed')));
    } finally {
      setLoading(false);
    }
  };

  // Run initial prediction on load
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load from the API
    handleRecommend();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs once on mount; the handler is recreated every render
  }, []);

  const loadFarmProfile = () => {
    if (!activeFarm) {
      toast.error(t('cropPlanner.noFarm'));
      return;
    }
    setFormData({
      nitrogen: activeFarm.nitrogen ?? 80,
      phosphorus: activeFarm.phosphorus ?? 45,
      potassium: activeFarm.potassium ?? 45,
      temperature: 25.0,
      humidity: 78.0,
      ph: activeFarm.soil_ph ?? 6.8,
      rainfall: 180.0,
    });
    if (activeFarm.area_acres) setAreaAcres(activeFarm.area_acres);
    toast.success(t('cropPlanner.farmLoaded', { name: activeFarm.name }));
  };

  // Engine text (crop names, statuses, reasons) translated in one batch; the catalog only while it is open.
  const engineTexts = useMemo(() => {
    const s = results?.soil_summary;
    const list = s ? [s.nitrogen_status, s.phosphorus_status, s.potassium_status, s.ph_reaction, s.rainfall_regime] : [];
    for (const rec of results?.recommendations || []) {
      list.push(rec.crop, rec.season, rec.category, rec.water_requirement, rec.agronomic_reason);
    }
    if (showCatalog && catalog?.crops) {
      for (const info of Object.values(catalog.crops)) list.push(info.name, info.category, info.season?.split(' ')[0]);
    }
    return list.map((x) => x ?? '');
  }, [results, catalog, showCatalog]);
  const engineOut = useTx(engineTexts);
  const txMap = new Map(engineTexts.map((x, i) => [x, engineOut[i]]));
  const tx = (x) => (x ? txMap.get(x) ?? x : x);

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-3)' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <span className="badge badge-success">{t('cropPlanner.badge')}</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              {t('cropPlanner.tagline')}
            </span>
          </div>
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800, marginTop: 'var(--space-1)' }}>
            {t('cropPlanner.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
            {t('cropPlanner.subtitle')}
          </p>
        </div>

        <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
          {activeFarm && (
            <button
              onClick={loadFarmProfile}
              className="btn btn-secondary btn-sm"
              style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-1)' }}
            >
              <FiMapPin style={{ color: 'var(--primary-500)' }} /> {t('cropPlanner.loadFarm')}
            </button>
          )}
          <button
            onClick={() => setShowCatalog(!showCatalog)}
            className="btn btn-secondary btn-sm"
          >
            <FiLayers /> {showCatalog ? t('cropPlanner.hideCatalog') : t('cropPlanner.viewCatalog')}
          </button>
        </div>
      </div>

      {/* Expandable 22 Crop Catalog */}
      {showCatalog && catalog && (
        <div className="card animate-fade-in" style={{ backgroundColor: 'var(--bg-tertiary)', border: '1px solid var(--border-focus)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>
              {t('cropPlanner.catalogTitle', { count: catalog.total_crops })}
            </h2>
            <button onClick={() => setShowCatalog(false)} className="btn btn-ghost btn-sm">{t('cropPlanner.close')}</button>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-3)', maxHeight: '300px', overflowY: 'auto' }}>
            {Object.entries(catalog.crops).map(([key, info]) => (
              <div key={key} style={{ padding: 'var(--space-3)', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-md)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 'var(--text-sm)' }}>{tx(info.name)}</div>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{info.hindi_name} • {tx(info.category)}</div>
                  </div>
                  <span className="badge badge-info" style={{ fontSize: '0.65rem' }}>{tx(info.season.split(' ')[0])}</span>
                </div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginTop: 'var(--space-2)' }}>
                  {t('cropPlanner.avgMandi')} <strong>Rs. {info.avg_mandi_price_per_quintal}/q</strong>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Workspace Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', gap: 'var(--space-6)', alignItems: 'flex-start' }}>
        {/* Left Column: Soil & Climate Input Form */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <FiCompass style={{ color: 'var(--primary-500)' }} />
              {t('cropPlanner.fieldParams')}
            </h2>
            <span className="badge badge-success">{t('cropPlanner.dimensions')}</span>
          </div>

          <form onSubmit={handleRecommend} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            {/* Land Area */}
            <div className="input-group">
              <label className="input-label" htmlFor="areaAcres">
                {t('cropPlanner.landSize')}
              </label>
              <input
                id="areaAcres"
                type="number"
                step="0.5"
                min="0.1"
                className="input"
                value={areaAcres}
                onChange={(e) => setAreaAcres(parseFloat(e.target.value) || 1)}
              />
            </div>

            <div style={{ borderTop: '1px solid var(--border-secondary)', margin: 'var(--space-1) 0' }} />

            {/* Soil Nutrients */}
            <div style={{ fontWeight: 700, fontSize: 'var(--text-xs)', color: 'var(--primary-500)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              {t('cropPlanner.soilNutrients')}
            </div>

            <div className="input-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <label className="input-label" htmlFor="nitrogen">{t('cropPlanner.nitrogen')}</label>
                <span style={{ fontWeight: 600 }}>{formData.nitrogen} kg/ha</span>
              </div>
              <input
                id="nitrogen"
                name="nitrogen"
                type="range"
                min="0"
                max="140"
                step="1"
                value={formData.nitrogen}
                onChange={handleChange}
                style={{ accentColor: 'var(--primary-500)' }}
              />
            </div>

            <div className="input-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <label className="input-label" htmlFor="phosphorus">{t('cropPlanner.phosphorus')}</label>
                <span style={{ fontWeight: 600 }}>{formData.phosphorus} kg/ha</span>
              </div>
              <input
                id="phosphorus"
                name="phosphorus"
                type="range"
                min="5"
                max="145"
                step="1"
                value={formData.phosphorus}
                onChange={handleChange}
                style={{ accentColor: 'var(--primary-500)' }}
              />
            </div>

            <div className="input-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <label className="input-label" htmlFor="potassium">{t('cropPlanner.potassium')}</label>
                <span style={{ fontWeight: 600 }}>{formData.potassium} kg/ha</span>
              </div>
              <input
                id="potassium"
                name="potassium"
                type="range"
                min="5"
                max="205"
                step="1"
                value={formData.potassium}
                onChange={handleChange}
                style={{ accentColor: 'var(--primary-500)' }}
              />
            </div>

            <div className="input-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <label className="input-label" htmlFor="ph">{t('cropPlanner.soilPh')}</label>
                <span style={{ fontWeight: 600 }}>{formData.ph}</span>
              </div>
              <input
                id="ph"
                name="ph"
                type="range"
                min="3.5"
                max="9.5"
                step="0.1"
                value={formData.ph}
                onChange={handleChange}
                style={{ accentColor: 'var(--primary-500)' }}
              />
            </div>

            <div style={{ borderTop: '1px solid var(--border-secondary)', margin: 'var(--space-1) 0' }} />

            {/* Climate & Weather */}
            <div style={{ fontWeight: 700, fontSize: 'var(--text-xs)', color: 'var(--primary-500)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              {t('cropPlanner.climate')}
            </div>

            <div className="input-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <label className="input-label" htmlFor="temperature">{t('cropPlanner.temperature')}</label>
                <span style={{ fontWeight: 600 }}>{formData.temperature} °C</span>
              </div>
              <input
                id="temperature"
                name="temperature"
                type="range"
                min="8"
                max="45"
                step="0.5"
                value={formData.temperature}
                onChange={handleChange}
                style={{ accentColor: 'var(--accent-500)' }}
              />
            </div>

            <div className="input-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <label className="input-label" htmlFor="humidity">{t('cropPlanner.humidity')}</label>
                <span style={{ fontWeight: 600 }}>{formData.humidity} %</span>
              </div>
              <input
                id="humidity"
                name="humidity"
                type="range"
                min="15"
                max="100"
                step="1"
                value={formData.humidity}
                onChange={handleChange}
                style={{ accentColor: '#38bdf8' }}
              />
            </div>

            <div className="input-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <label className="input-label" htmlFor="rainfall">{t('cropPlanner.rainfall')}</label>
                <span style={{ fontWeight: 600 }}>{formData.rainfall} mm</span>
              </div>
              <input
                id="rainfall"
                name="rainfall"
                type="range"
                min="20"
                max="300"
                step="5"
                value={formData.rainfall}
                onChange={handleChange}
                style={{ accentColor: '#38bdf8' }}
              />
            </div>

            <button
              type="submit"
              className="btn btn-primary btn-lg"
              disabled={loading}
              style={{ width: '100%', marginTop: 'var(--space-2)' }}
            >
              {loading ? (
                <>
                  <span className="spinner" />
                  <span>{t('cropPlanner.evaluating')}</span>
                </>
              ) : (
                <>
                  <FiCompass />
                  <span>{t('cropPlanner.generate')}</span>
                </>
              )}
            </button>
          </form>
        </div>

        {/* Right Column: Recommendations & Profitability Cards */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {results && results.soil_summary && (
            <div className="card" style={{ padding: 'var(--space-4)', backgroundColor: 'var(--bg-tertiary)' }}>
              <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 'var(--space-2)' }}>
                {t('cropPlanner.summaryTitle')}
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                <span className="badge badge-success">{t('cropPlanner.nStatus', { v: tx(results.soil_summary.nitrogen_status) })}</span>
                <span className="badge badge-success">{t('cropPlanner.pStatus', { v: tx(results.soil_summary.phosphorus_status) })}</span>
                <span className="badge badge-success">{t('cropPlanner.kStatus', { v: tx(results.soil_summary.potassium_status) })}</span>
                <span className="badge badge-info">{t('cropPlanner.soilStatus', { v: tx(results.soil_summary.ph_reaction) })}</span>
                <span className="badge badge-warning">{tx(results.soil_summary.rainfall_regime)}</span>
              </div>
            </div>
          )}

          {/* Recommendations List */}
          {results && results.recommendations && results.recommendations.map((rec) => {
            const isTop = rec.rank === 1;
            return (
              <div
                key={rec.crop_key}
                className="card animate-fade-in-up"
                style={{
                  border: isTop ? '2px solid var(--primary-500)' : '1px solid var(--border-primary)',
                  backgroundColor: 'var(--bg-card)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 'var(--space-4)',
                  boxShadow: isTop ? 'var(--shadow-glow)' : 'var(--shadow-sm)',
                }}
              >
                {/* Card Header */}
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                      <span className={`badge ${isTop ? 'badge-success' : 'badge-info'}`}>
                        {isTop ? t('cropPlanner.topRecommended') : t('cropPlanner.alternative', { rank: rec.rank })}
                      </span>
                      <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>
                        {tx(rec.season)}
                      </span>
                    </div>
                    <h3 style={{ fontSize: 'var(--text-xl)', fontWeight: 800, marginTop: '4px', color: 'var(--text-primary)' }}>
                      {tx(rec.crop)} <span style={{ fontSize: 'var(--text-sm)', fontWeight: 500, color: 'var(--text-secondary)' }}>({rec.hindi_name})</span>
                    </h3>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>
                      {t('cropPlanner.meta', { category: tx(rec.category), days: rec.duration_days, water: tx(rec.water_requirement) })}
                    </div>
                  </div>

                  {/* Confidence Progress Meter */}
                  <div style={{ textAlign: 'right', minWidth: '110px' }}>
                    <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 800, color: 'var(--primary-500)' }}>
                      {rec.suitability_score != null ? rec.confidence_percentage : '–'}
                    </div>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('cropPlanner.suitability')}</div>
                    <div style={{
                      height: '6px',
                      borderRadius: 'var(--radius-full)',
                      backgroundColor: 'var(--bg-tertiary)',
                      overflow: 'hidden',
                      marginTop: '4px',
                      width: '100%'
                    }}>
                      <div style={{
                        width: rec.suitability_score != null ? `${rec.suitability_score}%` : 0,
                        height: '100%',
                        backgroundColor: 'var(--primary-500)',
                      }} />
                    </div>
                  </div>
                </div>

                {/* Agronomic Reason */}
                <div style={{
                  padding: 'var(--space-3) var(--space-4)',
                  borderRadius: 'var(--radius-lg)',
                  backgroundColor: 'var(--bg-tertiary)',
                  fontSize: 'var(--text-xs)',
                  color: 'var(--text-secondary)',
                  lineHeight: 1.5,
                }}>
                  <strong>{t('cropPlanner.justification')}</strong> {tx(rec.agronomic_reason)}
                </div>

                {/* Economic Decision Support Grid */}
                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))',
                  gap: 'var(--space-3)',
                  padding: 'var(--space-3)',
                  borderRadius: 'var(--radius-lg)',
                  backgroundColor: 'var(--bg-secondary)',
                  border: '1px solid var(--border-secondary)',
                }}>
                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-tertiary)', textTransform: 'uppercase' }}>
                      {t('cropPlanner.estYield', { area: areaAcres })}
                    </div>
                    <div style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--text-primary)', marginTop: '2px' }}>
                      {t('cropPlanner.quintals', { v: rec.estimated_yield_quintal })}
                    </div>
                  </div>

                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-tertiary)', textTransform: 'uppercase' }}>
                      {t('cropPlanner.mandiRate')}
                    </div>
                    <div style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--text-primary)', marginTop: '2px' }}>
                      Rs. {rec.avg_mandi_rate_per_quintal?.toLocaleString()}/q
                    </div>
                  </div>

                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-tertiary)', textTransform: 'uppercase' }}>
                      {t('cropPlanner.inputCost')}
                    </div>
                    <div style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--danger-500)', marginTop: '2px' }}>
                      Rs. {rec.estimated_cost_rs?.toLocaleString()}
                    </div>
                  </div>

                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-tertiary)', textTransform: 'uppercase' }}>
                      {t('cropPlanner.netProfit')}
                    </div>
                    <div style={{ fontSize: 'var(--text-sm)', fontWeight: 800, color: 'var(--primary-500)', marginTop: '2px' }}>
                      Rs. {rec.estimated_net_profit_rs?.toLocaleString()}
                    </div>
                  </div>

                  <div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-tertiary)', textTransform: 'uppercase' }}>
                      {t('cropPlanner.roi')}
                    </div>
                    <div style={{ fontSize: 'var(--text-sm)', fontWeight: 800, color: 'var(--accent-500)', marginTop: '2px' }}>
                      {rec.roi_percent}%
                    </div>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
