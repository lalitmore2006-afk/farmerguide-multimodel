import React, { useState, useEffect, useMemo } from 'react';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { useFarmStore } from '../store/useFarmStore';
import toast from 'react-hot-toast';
import {
  FiCheckCircle, FiAlertTriangle, FiPrinter, FiShield,
  FiZap, FiLayers, FiDollarSign, FiAward, FiArrowRight, FiInfo
} from 'react-icons/fi';
import { RiSeedlingLine, RiFlaskLine, RiLeafLine } from 'react-icons/ri';
import { useT, useTx } from '../i18n';

export const SoilAdvisory = () => {
  const { activeFarm } = useFarmStore();
  const t = useT();

  // Inputs
  const [cropName, setCropName] = useState('wheat');
  const [farmAcres, setFarmAcres] = useState(activeFarm?.area_acres || 5.0);
  const [nitrogen, setNitrogen] = useState(240); // kg/ha
  const [phosphorus, setPhosphorus] = useState(14); // kg/ha
  const [potassium, setPotassium] = useState(180); // kg/ha
  const [ph, setPh] = useState(7.2);
  const [organicCarbon, setOrganicCarbon] = useState(0.48); // %
  const [ec, setEc] = useState(0.6); // dS/m
  const [includeMicros, setIncludeMicros] = useState(true);
  const [zinc, setZinc] = useState(0.45);
  const [iron, setIron] = useState(4.8);

  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [activePlan, setActivePlan] = useState('plan_a_standard');

  const presets = [
    { key: 'black', n: 230, p: 12, k: 310, ph: 7.8, oc: 0.52, ec: 0.7, zn: 0.55 },
    { key: 'alluvial', n: 310, p: 22, k: 210, ph: 7.1, oc: 0.68, ec: 0.5, zn: 0.75 },
    { key: 'red', n: 190, p: 8, k: 130, ph: 5.4, oc: 0.42, ec: 0.3, zn: 0.40 },
    { key: 'saline', n: 170, p: 9, k: 260, ph: 8.7, oc: 0.35, ec: 2.2, zn: 0.38 }
  ];

  const applyPreset = (preset) => {
    setNitrogen(preset.n);
    setPhosphorus(preset.p);
    setPotassium(preset.k);
    setPh(preset.ph);
    setOrganicCarbon(preset.oc);
    setEc(preset.ec);
    setZinc(preset.zn);
    toast.success(t('soilAdvisory.presetApplied', { name: t(`soilAdvisory.presets.${preset.key}`) }));
  };

  const handleFetchAdvisory = async () => {
    setLoading(true);
    try {
      const payload = {
        crop_name: cropName,
        farm_area_acres: parseFloat(farmAcres) || 1.0,
        nitrogen: parseFloat(nitrogen),
        phosphorus: parseFloat(phosphorus),
        potassium: parseFloat(potassium),
        ph: parseFloat(ph),
        organic_carbon: parseFloat(organicCarbon),
        electrical_conductivity: parseFloat(ec),
        micronutrients: includeMicros ? { zinc: parseFloat(zinc), iron: parseFloat(iron) } : null
      };

      const res = await api.post('/soil/advisory', payload);
      setResult(res.data);
      toast.success(t('soilAdvisory.updated'));
    } catch (err) {
      toast.error(getErrorMessage(err, t('soilAdvisory.failed')));
    } finally {
      setLoading(false);
    }
  };

  // farmAcres is already initialised from the active farm, so the first advisory uses it.
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load from the API
    handleFetchAdvisory();
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs once on mount; the handler is recreated every render
  }, []);

  const getScoreColor = (score) => {
    if (score >= 80) return 'var(--primary-500)';
    if (score >= 65) return 'var(--info-500)';
    if (score >= 50) return 'var(--warning-500)';
    return 'var(--danger-500)';
  };

  // Engine text (statuses, summaries, plan descriptions, schedule notes, amendment reasons) translated
  // in one batch. Fertilizer product names, bag counts, prices and doses stay as given.
  const engineTexts = useMemo(() => {
    const list = [];
    const sh = result?.soil_health;
    if (sh) {
      list.push(sh.health_category, sh.summary, sh.soil_properties?.ph?.status, sh.soil_properties?.electrical_conductivity?.status);
      for (const [k, item] of Object.entries(sh.macronutrients || {})) list.push(k.replace('_', ' '), item.status);
      for (const m of Object.values(sh.micronutrients || {})) list.push(m.label, m.status);
    }
    const fa = result?.fertilizer_advisory;
    if (fa) {
      list.push(fa.crop_name, fa.bio_fertilizer_advisory?.application_instructions);
      for (const plan of Object.values(fa.fertilizer_plans || {})) list.push(plan.name, plan.description);
      for (const s of fa.split_schedule || []) list.push(s.stage, s.timing, s.notes);
      for (const a of fa.soil_amendments || []) list.push(a.type, a.reason, a.application);
    }
    return list.map((x) => x ?? '');
  }, [result]);
  const engineOut = useTx(engineTexts);
  const txMap = new Map(engineTexts.map((x, i) => [x, engineOut[i]]));
  const tx = (x) => (x ? txMap.get(x) ?? x : x);

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Header Banner */}
      <div style={{
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: 'var(--space-4)',
        padding: 'var(--space-6)',
        borderRadius: 'var(--radius-xl)',
        background: 'linear-gradient(135deg, #134e4a, #064e3b)',
        color: '#ffffff',
        boxShadow: 'var(--shadow-lg)'
      }}>
        <div>
          <div style={{ display: 'flex', gap: 'var(--space-2)', marginBottom: 'var(--space-2)' }}>
            <span style={{
              background: 'rgba(52, 211, 153, 0.25)',
              border: '1px solid rgba(52, 211, 153, 0.4)',
              color: '#a7f3d0',
              padding: '2px 10px',
              borderRadius: '999px',
              fontSize: 'var(--text-xs)',
              fontWeight: 700
            }}>
              {t('soilAdvisory.stepBadge')}
            </span>
            <span style={{
              background: 'rgba(255, 255, 255, 0.15)',
              color: '#ffffff',
              padding: '2px 10px',
              borderRadius: '999px',
              fontSize: 'var(--text-xs)',
              fontWeight: 600
            }}>
              {t('soilAdvisory.cardBadge')}
            </span>
          </div>
          <h1 style={{ fontSize: 'var(--text-2xl)', fontWeight: 800, margin: 0 }}>
            {t('soilAdvisory.title')}
          </h1>
          <p style={{ color: '#d1fae5', fontSize: 'var(--text-sm)', marginTop: '4px', maxWidth: '640px' }}>
            {t('soilAdvisory.subtitle')}
          </p>
        </div>

        <button
          onClick={() => window.print()}
          className="btn"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            color: '#fff',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            display: 'inline-flex',
            alignItems: 'center',
            gap: 'var(--space-2)',
            padding: 'var(--space-2) var(--space-4)'
          }}
        >
          <FiPrinter />
          <span>{t('soilAdvisory.print')}</span>
        </button>
      </div>

      {/* Main Grid: Form Left, Results Right */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))',
        gap: 'var(--space-6)',
        alignItems: 'start'
      }}>
        {/* Left Column: Form & Presets */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          {/* Quick Presets */}
          <div className="card" style={{ padding: 'var(--space-4)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
              <span style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-tertiary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                <FiZap style={{ color: 'var(--accent-500)' }} /> {t('soilAdvisory.presetsTitle')}
              </span>
              {activeFarm && (
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--primary-500)', fontWeight: 600 }}>
                  {t('soilAdvisory.activeFarm', { name: activeFarm.name, acres: activeFarm.area_acres })}
                </span>
              )}
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
              {presets.map((p, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => applyPreset(p)}
                  className="btn btn-secondary"
                  style={{
                    padding: 'var(--space-2)',
                    textAlign: 'left',
                    fontSize: 'var(--text-xs)',
                    display: 'flex',
                    flexDirection: 'column',
                    alignItems: 'flex-start',
                    gap: '2px'
                  }}
                >
                  <span style={{ fontWeight: 600 }}>{t(`soilAdvisory.presets.${p.key}`)}</span>
                  <span style={{ color: 'var(--text-tertiary)', fontSize: '0.7rem' }}>pH {p.ph} • N {p.n}</span>
                </button>
              ))}
            </div>
          </div>

          {/* Form Card */}
          <div className="card" style={{ padding: 'var(--space-5)', display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            <h3 style={{ fontSize: 'var(--text-md)', fontWeight: 700, margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
              <RiFlaskLine style={{ color: 'var(--primary-500)' }} /> {t('soilAdvisory.formTitle')}
            </h3>

            {/* Target Crop & Area */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-3)' }}>
              <div className="input-group">
                <label className="input-label">{t('soilAdvisory.targetCrop')}</label>
                <select
                  className="input"
                  value={cropName}
                  onChange={(e) => setCropName(e.target.value)}
                >
                  <option value="wheat">{t('soilAdvisory.crops.wheat')}</option>
                  <option value="rice">{t('soilAdvisory.crops.rice')}</option>
                  <option value="cotton">{t('soilAdvisory.crops.cotton')}</option>
                  <option value="maize">{t('soilAdvisory.crops.maize')}</option>
                  <option value="sugarcane">{t('soilAdvisory.crops.sugarcane')}</option>
                  <option value="soybean">{t('soilAdvisory.crops.soybean')}</option>
                  <option value="tomato">{t('soilAdvisory.crops.tomato')}</option>
                  <option value="potato">{t('soilAdvisory.crops.potato')}</option>
                  <option value="onion">{t('soilAdvisory.crops.onion')}</option>
                  <option value="chickpea">{t('soilAdvisory.crops.chickpea')}</option>
                  <option value="mustard">{t('soilAdvisory.crops.mustard')}</option>
                  <option value="groundnut">{t('soilAdvisory.crops.groundnut')}</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label">{t('soilAdvisory.farmArea')}</label>
                <input
                  type="number"
                  step="0.5"
                  min="0.5"
                  max="500"
                  className="input"
                  value={farmAcres}
                  onChange={(e) => setFarmAcres(e.target.value)}
                />
              </div>
            </div>

            {/* Macronutrients N-P-K */}
            <div>
              <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 'var(--space-2)' }}>
                {t('soilAdvisory.npkTitle')}
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 'var(--space-2)' }}>
                <div className="input-group">
                  <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.nitrogen')}</label>
                  <input
                    type="number"
                    className="input"
                    value={nitrogen}
                    onChange={(e) => setNitrogen(e.target.value)}
                  />
                  <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.optRange', { range: '280-560' })}</span>
                </div>

                <div className="input-group">
                  <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.phosphorus')}</label>
                  <input
                    type="number"
                    className="input"
                    value={phosphorus}
                    onChange={(e) => setPhosphorus(e.target.value)}
                  />
                  <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.optRange', { range: '10-25' })}</span>
                </div>

                <div className="input-group">
                  <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.potassium')}</label>
                  <input
                    type="number"
                    className="input"
                    value={potassium}
                    onChange={(e) => setPotassium(e.target.value)}
                  />
                  <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.optRange', { range: '108-280' })}</span>
                </div>
              </div>
            </div>

            {/* pH, OC, EC */}
            <div>
              <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 'var(--space-2)' }}>
                {t('soilAdvisory.reactionTitle')}
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 'var(--space-2)' }}>
                <div className="input-group">
                  <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.phLevel')}</label>
                  <input
                    type="number"
                    step="0.1"
                    min="3.0"
                    max="11.0"
                    className="input"
                    value={ph}
                    onChange={(e) => setPh(e.target.value)}
                  />
                  <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.ideal', { range: '6.5-7.5' })}</span>
                </div>

                <div className="input-group">
                  <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.organicC')}</label>
                  <input
                    type="number"
                    step="0.05"
                    className="input"
                    value={organicCarbon}
                    onChange={(e) => setOrganicCarbon(e.target.value)}
                  />
                  <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.optRange', { range: '>0.75%' })}</span>
                </div>

                <div className="input-group">
                  <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.ec')}</label>
                  <input
                    type="number"
                    step="0.1"
                    className="input"
                    value={ec}
                    onChange={(e) => setEc(e.target.value)}
                  />
                  <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.safeBelow', { v: '1.0' })}</span>
                </div>
              </div>
            </div>

            {/* Micronutrients */}
            <div style={{ paddingTop: 'var(--space-2)', borderTop: '1px solid var(--border-primary)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-2)' }}>
                <span style={{ fontSize: 'var(--text-xs)', fontWeight: 600, color: 'var(--text-secondary)' }}>
                  {t('soilAdvisory.includeMicros')}
                </span>
                <input
                  type="checkbox"
                  checked={includeMicros}
                  onChange={(e) => setIncludeMicros(e.target.checked)}
                />
              </div>

              {includeMicros && (
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
                  <div className="input-group">
                    <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.zinc')}</label>
                    <input
                      type="number"
                      step="0.05"
                      className="input"
                      value={zinc}
                      onChange={(e) => setZinc(e.target.value)}
                    />
                    <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.critical', { v: '0.60' })}</span>
                  </div>

                  <div className="input-group">
                    <label className="input-label" style={{ fontSize: 'var(--text-xs)' }}>{t('soilAdvisory.iron')}</label>
                    <input
                      type="number"
                      step="0.1"
                      className="input"
                      value={iron}
                      onChange={(e) => setIron(e.target.value)}
                    />
                    <span style={{ fontSize: '0.65rem', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.critical', { v: '4.50' })}</span>
                  </div>
                </div>
              )}
            </div>

            {/* Submit Button */}
            <button
              type="button"
              onClick={handleFetchAdvisory}
              disabled={loading}
              className="btn btn-primary"
              style={{ width: '100%', padding: 'var(--space-3)', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px' }}
            >
              {loading ? (
                <span className="spinner" />
              ) : (
                <>
                  <RiSeedlingLine />
                  <span>{t('soilAdvisory.update')}</span>
                </>
              )}
            </button>
          </div>
        </div>

        {/* Right Column: Advisory Results */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-5)' }}>
          {result ? (
            <>
              {/* Scorecard Box */}
              <div className="card" style={{ padding: 'var(--space-5)', display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                  <div>
                    <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-tertiary)' }}>
                      {t('soilAdvisory.fertilityIndex')}
                    </div>
                    <div style={{ display: 'flex', alignItems: 'baseline', gap: '8px', marginTop: '4px' }}>
                      <span style={{ fontSize: 'var(--text-3xl)', fontWeight: 900, color: getScoreColor(result.soil_health.health_score) }}>
                        {result.soil_health.health_score}
                      </span>
                      <span style={{ color: 'var(--text-tertiary)', fontSize: 'var(--text-sm)' }}>/ 100</span>
                      <span className="badge badge-success" style={{ marginLeft: '8px' }}>
                        {tx(result.soil_health.health_category)}
                      </span>
                    </div>
                  </div>

                  <p style={{ margin: 0, fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', maxWidth: '320px' }}>
                    {tx(result.soil_health.summary)}
                  </p>
                </div>

                {/* Macronutrient Ratings Grid */}
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 'var(--space-2)' }}>
                  {Object.entries(result.soil_health.macronutrients).map(([k, item]) => (
                    <div key={k} style={{
                      padding: 'var(--space-3)',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-secondary)',
                      border: '1px solid var(--border-primary)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: '4px'
                    }}>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', textTransform: 'capitalize' }}>
                        {tx(k.replace('_', ' '))}
                      </div>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontWeight: 700, fontSize: 'var(--text-sm)' }}>
                          {item.value} <span style={{ fontSize: '0.65rem', fontWeight: 400, color: 'var(--text-tertiary)' }}>{item.unit}</span>
                        </span>
                        <span style={{
                          fontSize: '0.65rem',
                          fontWeight: 700,
                          padding: '1px 6px',
                          borderRadius: '4px',
                          color: '#fff',
                          backgroundColor: item.color
                        }}>
                          {tx(item.status)}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>

                {/* Soil Reaction (pH) and EC */}
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
                  <div style={{
                    padding: 'var(--space-3)',
                    borderRadius: 'var(--radius-md)',
                    backgroundColor: 'var(--bg-secondary)',
                    border: '1px solid var(--border-primary)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}>
                    <div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.soilReaction')}</div>
                      <div style={{ fontWeight: 800, fontSize: 'var(--text-md)', marginTop: '2px' }}>
                        {result.soil_health.soil_properties.ph.value}
                      </div>
                    </div>
                    <span style={{
                      fontSize: '0.7rem',
                      fontWeight: 700,
                      padding: '2px 8px',
                      borderRadius: '4px',
                      color: '#fff',
                      backgroundColor: result.soil_health.soil_properties.ph.color
                    }}>
                      {tx(result.soil_health.soil_properties.ph.status)}
                    </span>
                  </div>

                  <div style={{
                    padding: 'var(--space-3)',
                    borderRadius: 'var(--radius-md)',
                    backgroundColor: 'var(--bg-secondary)',
                    border: '1px solid var(--border-primary)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}>
                    <div>
                      <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.salinity')}</div>
                      <div style={{ fontWeight: 800, fontSize: 'var(--text-md)', marginTop: '2px' }}>
                        {result.soil_health.soil_properties.electrical_conductivity.value} dS/m
                      </div>
                    </div>
                    <span style={{
                      fontSize: '0.7rem',
                      fontWeight: 700,
                      padding: '2px 8px',
                      borderRadius: '4px',
                      color: '#fff',
                      backgroundColor: result.soil_health.soil_properties.electrical_conductivity.color
                    }}>
                      {tx(result.soil_health.soil_properties.electrical_conductivity.status)}
                    </span>
                  </div>
                </div>

                {/* Micronutrients Alert */}
                {result.soil_health.micronutrients && Object.keys(result.soil_health.micronutrients).length > 0 && (
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-2)', paddingTop: 'var(--space-2)', borderTop: '1px solid var(--border-primary)' }}>
                    {Object.entries(result.soil_health.micronutrients).map(([mKey, mVal]) => (
                      <span key={mKey} className={mVal.status === 'Deficient' ? 'badge badge-danger' : 'badge badge-success'}>
                        {mVal.status === 'Deficient' ? <FiAlertTriangle /> : <FiCheckCircle />}
                        {tx(mVal.label)}: {mVal.value} {mVal.unit} ({tx(mVal.status)})
                      </span>
                    ))}
                  </div>
                )}
              </div>

              {/* Commercial Fertilizer Prescription Card */}
              <div className="card" style={{ padding: 'var(--space-5)', display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                  <div>
                    <h3 style={{ fontSize: 'var(--text-lg)', fontWeight: 800, margin: 0, display: 'flex', alignItems: 'center', gap: '8px' }}>
                      <FiAward style={{ color: 'var(--primary-500)' }} /> {t('soilAdvisory.prescription')}
                    </h3>
                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', marginTop: '2px' }}>
                      {t('soilAdvisory.formulatedFor', { acres: result.fertilizer_advisory.farm_area_acres, crop: tx(result.fertilizer_advisory.crop_name) })}
                    </div>
                  </div>

                  {/* Plan Switcher */}
                  <div style={{ display: 'flex', gap: 'var(--space-1)', background: 'var(--bg-secondary)', padding: '3px', borderRadius: 'var(--radius-md)' }}>
                    <button
                      onClick={() => setActivePlan('plan_a_standard')}
                      className={`btn btn-sm ${activePlan === 'plan_a_standard' ? 'btn-primary' : 'btn-ghost'}`}
                    >
                      {t('soilAdvisory.planA')}
                    </button>
                    <button
                      onClick={() => setActivePlan('plan_b_sulphur_rich')}
                      className={`btn btn-sm ${activePlan === 'plan_b_sulphur_rich' ? 'btn-primary' : 'btn-ghost'}`}
                    >
                      {t('soilAdvisory.planB')}
                    </button>
                  </div>
                </div>

                {/* Plan Details & Commercial Bags */}
                {(() => {
                  const plan = result.fertilizer_advisory.fertilizer_plans[activePlan];
                  return (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
                      <div style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        padding: 'var(--space-3)',
                        borderRadius: 'var(--radius-md)',
                        backgroundColor: 'rgba(34, 197, 94, 0.08)',
                        border: '1px solid rgba(34, 197, 94, 0.2)'
                      }}>
                        <div>
                          <div style={{ fontWeight: 700, fontSize: 'var(--text-sm)', color: 'var(--primary-600)' }}>{tx(plan.name)}</div>
                          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{tx(plan.description)}</div>
                        </div>
                        <div style={{ textAlign: 'right' }}>
                          <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('soilAdvisory.totalCost')}</div>
                          <div style={{ fontSize: 'var(--text-lg)', fontWeight: 800, color: 'var(--primary-600)' }}>
                            ₹{plan.total_cost_inr.toLocaleString('en-IN')}
                          </div>
                        </div>
                      </div>

                      {/* 3 Bag Cards */}
                      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 'var(--space-3)' }}>
                        {plan.bags.map((b, idx) => (
                          <div key={idx} style={{
                            padding: 'var(--space-3)',
                            borderRadius: 'var(--radius-lg)',
                            backgroundColor: 'var(--bg-secondary)',
                            border: '1px solid var(--border-primary)',
                            display: 'flex',
                            flexDirection: 'column',
                            justifyContent: 'space-between'
                          }}>
                            <div>
                              <div style={{ fontSize: 'var(--text-xs)', fontWeight: 600, color: 'var(--text-secondary)' }}>{b.fertilizer}</div>
                              <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 900, color: 'var(--primary-500)', marginTop: '4px' }}>
                                {b.bags} <span style={{ fontSize: 'var(--text-xs)', fontWeight: 500, color: 'var(--text-tertiary)' }}>{t('soilAdvisory.bags')}</span>
                              </div>
                            </div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)', marginTop: 'var(--space-2)', paddingTop: 'var(--space-2)', borderTop: '1px solid var(--border-primary)' }}>
                              <span style={{ color: 'var(--text-tertiary)' }}>₹{b.unit_price}{t('soilAdvisory.perBag')}</span>
                              <span style={{ fontWeight: 700 }}>₹{b.total_cost}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })()}

                {/* Split Dose Schedule */}
                <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', paddingTop: 'var(--space-2)', borderTop: '1px solid var(--border-primary)' }}>
                  <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-tertiary)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                    <FiLayers style={{ color: 'var(--primary-500)' }} /> {t('soilAdvisory.splitTitle')}
                  </div>
                  {result.fertilizer_advisory.split_schedule.map((split, sIdx) => (
                    <div key={sIdx} style={{
                      padding: 'var(--space-3)',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: 'var(--bg-secondary)',
                      border: '1px solid var(--border-primary)',
                      fontSize: 'var(--text-xs)'
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700, color: 'var(--text-primary)' }}>
                        <span style={{ color: 'var(--primary-500)' }}>{tx(split.stage)}</span>
                        <span style={{ color: 'var(--text-tertiary)' }}>{tx(split.timing)}</span>
                      </div>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-1)', marginTop: '4px' }}>
                        {split.fertilizers.map((f, fIdx) => (
                          <span key={fIdx} style={{
                            padding: '2px 8px',
                            borderRadius: '4px',
                            backgroundColor: 'var(--bg-tertiary)',
                            fontWeight: 600,
                            color: 'var(--text-primary)'
                          }}>
                            {f}
                          </span>
                        ))}
                      </div>
                      <div style={{ marginTop: '4px', color: 'var(--text-tertiary)', fontStyle: 'italic' }}>
                        {tx(split.notes)}
                      </div>
                    </div>
                  ))}
                </div>

                {/* Bio-Fertilizer Cost Savings Card */}
                <div style={{
                  padding: 'var(--space-4)',
                  borderRadius: 'var(--radius-lg)',
                  background: 'linear-gradient(135deg, rgba(34, 197, 94, 0.12), rgba(16, 185, 129, 0.05))',
                  border: '1px solid rgba(34, 197, 94, 0.3)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 'var(--space-2)'
                }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 800, fontSize: 'var(--text-sm)', color: 'var(--primary-600)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <RiLeafLine /> {t('soilAdvisory.bioTitle')}
                    </span>
                    <span className="badge badge-success">
                      {t('soilAdvisory.save', { amount: result.fertilizer_advisory.bio_fertilizer_advisory.estimated_savings_inr })}
                    </span>
                  </div>
                  <p style={{ margin: 0, fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                    {tx(result.fertilizer_advisory.bio_fertilizer_advisory.application_instructions)}
                  </p>
                  <div style={{ display: 'flex', flexWrap: 'wrap', gap: 'var(--space-1)' }}>
                    <span className="badge badge-secondary">
                      {t('soilAdvisory.fym', { n: result.fertilizer_advisory.bio_fertilizer_advisory.fym_tonnes_required })}
                    </span>
                    {result.fertilizer_advisory.bio_fertilizer_advisory.recommended_strains.map((strain, stIdx) => (
                      <span key={stIdx} className="badge badge-secondary">
                        {strain}
                      </span>
                    ))}
                  </div>
                </div>

                {/* Soil Amendments (Lime / Gypsum if needed) */}
                {result.fertilizer_advisory.soil_amendments && result.fertilizer_advisory.soil_amendments.length > 0 && (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', paddingTop: 'var(--space-2)', borderTop: '1px solid var(--border-primary)' }}>
                    <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', color: 'var(--danger-500)', display: 'flex', alignItems: 'center', gap: '6px' }}>
                      <FiShield /> {t('soilAdvisory.amendments')}
                    </div>
                    {result.fertilizer_advisory.soil_amendments.map((amend, aIdx) => (
                      <div key={aIdx} style={{
                        padding: 'var(--space-3)',
                        borderRadius: 'var(--radius-md)',
                        backgroundColor: 'rgba(239, 68, 68, 0.08)',
                        border: '1px solid rgba(239, 68, 68, 0.2)',
                        fontSize: 'var(--text-xs)'
                      }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700, color: 'var(--danger-500)' }}>
                          <span>{tx(amend.type)}: {amend.material}</span>
                          <span>{amend.dosage}</span>
                        </div>
                        <div style={{ marginTop: '2px', color: 'var(--text-secondary)' }}>{tx(amend.reason)}</div>
                        <div style={{ marginTop: '2px', color: 'var(--text-tertiary)', fontStyle: 'italic' }}>{t('soilAdvisory.method')} {tx(amend.application)}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          ) : (
            <div className="card" style={{ padding: 'var(--space-8)', textAlign: 'center' }}>
              <RiFlaskLine style={{ fontSize: '2rem', color: 'var(--text-tertiary)', marginBottom: 'var(--space-2)' }} />
              <div style={{ fontWeight: 600 }}>{t('soilAdvisory.noAnalysis')}</div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
export default SoilAdvisory;
