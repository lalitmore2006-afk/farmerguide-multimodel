import React, { useState, useEffect, useMemo } from 'react';
import api from '../services/api';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../services/errors';
import { 
  FiShield, FiAlertTriangle, FiCheckCircle, FiSearch, 
  FiDroplet, FiClock, FiCheck, FiInfo, FiLayers, FiAlertOctagon 
} from 'react-icons/fi';
import { RiMedicineBottleLine, RiPlantLine, RiLeafLine } from 'react-icons/ri';
import { useT, useTx } from '../i18n';

// Official status wording (banned-list / safety check) -> hand-written category key.
const STATUS_CATEGORY = [
  [/^banned/i, 'banned'],
  [/^restricted/i, 'restricted'],
  [/^refused/i, 'refused'],
  [/^withdrawn/i, 'withdrawn'],
  [/^approved/i, 'approved'],
];

export const TreatmentAdvisor = () => {
  const t = useT();
  const [formData, setFormData] = useState({
    crop: 'Tomato',
    disease_or_pest: 'Early Blight',
    growth_stage: 'Vegetative',
    tank_capacity_litres: 15.0,
  });
  const [loading, setLoading] = useState(false);
  const [prescription, setPrescription] = useState(null);

  // Banned chemical safety checker state
  const [safetyQuery, setSafetyQuery] = useState('');
  const [safetyResult, setSafetyResult] = useState(null);
  const [checkingSafety, setCheckingSafety] = useState(false);

  // Catalogs
  const [bannedList, setBannedList] = useState([]);
  const [showBannedModal, setShowBannedModal] = useState(false);

  const fetchPrescription = async (overrideData) => {
    setLoading(true);
    const dataToSend = overrideData || formData;
    try {
      const res = await api.post('/treatment/recommend', dataToSend);
      setPrescription(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, t('treatment.loadFailed')));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load from the API
    fetchPrescription();
    // Load the banned-chemicals catalog
    api.get('/treatment/banned-list').then(res => setBannedList(res.data.banned_chemicals)).catch(() => {});
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs once on mount; the handler is recreated every render
  }, []);

  const handleFormChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: name === 'tank_capacity_litres' ? parseFloat(value) || 15 : value
    }));
  };

  const handleSafetyCheck = async (e) => {
    e.preventDefault();
    if (!safetyQuery.trim()) return;
    setCheckingSafety(true);
    try {
      const res = await api.post('/treatment/safety-check', { chemical_name: safetyQuery });
      setSafetyResult(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, t('treatment.safetyFailed')));
    } finally {
      setCheckingSafety(false);
    }
  };

  // Engine text (statuses, reasons, alerts, precautions, PPE rules) translated in one batch.
  // Chemical names, doses and FRAC codes stay as printed.
  const engineTexts = useMemo(() => {
    const list = [];
    if (showBannedModal) for (const item of bannedList) list.push(item.status, item.reason);
    if (safetyResult) list.push(safetyResult.status, safetyResult.reason);
    if (prescription) {
      list.push(prescription.crop, ...(prescription.safety_alerts || []), ...(prescription.general_ppe || []));
      const c = prescription.chemical_remedy;
      if (c) list.push(c.type, c.precautions);
      const o = prescription.organic_remedy;
      if (o) list.push(o.safety_category, o.type, o.benefits);
    }
    return list.map((x) => x ?? '');
  }, [showBannedModal, bannedList, safetyResult, prescription]);
  const engineOut = useTx(engineTexts);
  const txMap = new Map(engineTexts.map((x, i) => [x, engineOut[i]]));
  const tx = (x) => (x ? txMap.get(x) ?? x : x);
  // Legal status: a hand-written category in the app language, then the official English wording
  // (safety statements are never machine translated).
  const statusText = (status) => {
    const key = STATUS_CATEGORY.find(([re]) => re.test(status || ''))?.[1];
    if (!key) return tx(status);
    const label = t(`treatment.statusCategory.${key}`);
    return label === status ? status : `${label} — ${status}`;
  };

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-3)' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <span className="badge badge-success">{t('treatment.badge')}</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              {t('treatment.tagline')}
            </span>
          </div>
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800, marginTop: 'var(--space-1)' }}>
            {t('treatment.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
            {t('treatment.subtitle')}
          </p>
        </div>

        <button
          onClick={() => setShowBannedModal(!showBannedModal)}
          className="btn btn-secondary btn-sm"
          style={{ color: 'var(--danger-500)', border: '1px solid rgba(239, 68, 68, 0.3)' }}
        >
          <FiAlertOctagon /> {showBannedModal ? t('treatment.hideBanned') : t('treatment.viewBanned')}
        </button>
      </div>

      {/* Banned Chemicals Reference Card */}
      {showBannedModal && (
        <div className="card animate-fade-in" style={{ backgroundColor: 'rgba(239, 68, 68, 0.05)', border: '1px solid var(--danger-500)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, color: 'var(--danger-500)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <FiAlertOctagon /> {t('treatment.bannedTitle')}
            </h2>
            <button onClick={() => setShowBannedModal(false)} className="btn btn-ghost btn-sm">{t('treatment.close')}</button>
          </div>
          <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-3)' }}>
            {t('treatment.bannedIntro')}
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-3)' }}>
            {bannedList.map((item, i) => (
              <div key={i} style={{ padding: 'var(--space-3)', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-md)', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
                <div style={{ fontWeight: 700, fontSize: 'var(--text-sm)', color: 'var(--danger-500)' }}>{item.chemical}</div>
                <div style={{ fontSize: 'var(--text-xs)', fontWeight: 600, color: 'var(--text-primary)', marginTop: '2px' }}>{statusText(item.status)}</div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginTop: '4px', lineHeight: 1.4 }}>{tx(item.reason)}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Grid Layout */}
      <div style={{ display: 'grid', gridTemplateColumns: '360px 1fr', gap: 'var(--space-6)', alignItems: 'flex-start' }}>
        {/* Left Column: Prescription Query & Tank Selector Form */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="card">
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-4)' }}>
              <RiMedicineBottleLine style={{ color: 'var(--primary-500)' }} />
              {t('treatment.matcher')}
            </h2>

            <form onSubmit={(e) => { e.preventDefault(); fetchPrescription(); }} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="crop">{t('treatment.targetCrop')}</label>
                <select id="crop" name="crop" className="input" value={formData.crop} onChange={handleFormChange}>
                  <option value="Tomato">{t('treatment.crops.tomato')}</option>
                  <option value="Potato">{t('treatment.crops.potato')}</option>
                  <option value="Apple">{t('treatment.crops.apple')}</option>
                  <option value="Grape">{t('treatment.crops.grape')}</option>
                  <option value="Bell Pepper">{t('treatment.crops.pepper')}</option>
                  <option value="Corn (Maize)">{t('treatment.crops.corn')}</option>
                  <option value="Pomegranate">{t('treatment.crops.pomegranate')}</option>
                  <option value="Citrus">{t('treatment.crops.citrus')}</option>
                  <option value="Cotton">{t('treatment.crops.cotton')}</option>
                  <option value="Rice">{t('treatment.crops.rice')}</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="disease_or_pest">{t('treatment.pathogen')}</label>
                <select id="disease_or_pest" name="disease_or_pest" className="input" value={formData.disease_or_pest} onChange={handleFormChange}>
                  <option value="Early Blight">{t('treatment.pests.earlyBlight')}</option>
                  <option value="Late Blight">{t('treatment.pests.lateBlight')}</option>
                  <option value="Bacterial Spot">{t('treatment.pests.bacterialSpot')}</option>
                  <option value="Powdery Mildew">{t('treatment.pests.powderyMildew')}</option>
                  <option value="Two-Spotted Spider Mites">{t('treatment.pests.spiderMites')}</option>
                  <option value="Whiteflies">{t('treatment.pests.whiteflies')}</option>
                  <option value="Black Rot">{t('treatment.pests.blackRot')}</option>
                  <option value="Apple Scab">{t('treatment.pests.appleScab')}</option>
                  <option value="Septoria Leaf Spot">{t('treatment.pests.septoria')}</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="growth_stage">{t('treatment.stage')}</label>
                <select id="growth_stage" name="growth_stage" className="input" value={formData.growth_stage} onChange={handleFormChange}>
                  <option value="Seedling / Nursery">{t('treatment.stages.seedling')}</option>
                  <option value="Vegetative">{t('treatment.stages.vegetative')}</option>
                  <option value="Flowering">{t('treatment.stages.flowering')}</option>
                  <option value="Fruiting">{t('treatment.stages.fruiting')}</option>
                  <option value="Near Harvest">{t('treatment.stages.nearHarvest')}</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="tank_capacity_litres">
                  {t('treatment.tankCapacity')} <strong>{t('treatment.litres', { n: formData.tank_capacity_litres })}</strong>
                </label>
                <select id="tank_capacity_litres" name="tank_capacity_litres" className="input" value={formData.tank_capacity_litres} onChange={handleFormChange}>
                  <option value={15}>{t('treatment.tanks.t15')}</option>
                  <option value={20}>{t('treatment.tanks.t20')}</option>
                  <option value={100}>{t('treatment.tanks.t100')}</option>
                  <option value={200}>{t('treatment.tanks.t200')}</option>
                </select>
              </div>

              <button
                type="submit"
                className="btn btn-primary btn-lg"
                disabled={loading}
                style={{ width: '100%', marginTop: 'var(--space-2)' }}
              >
                {loading ? <span className="spinner" /> : <><RiMedicineBottleLine /> {t('treatment.calculate')}</>}
              </button>
            </form>
          </div>

          {/* Quick Chemical Safety Verification Checker */}
          <div className="card">
            <h3 style={{ fontSize: 'var(--text-sm)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-2)' }}>
              <FiShield style={{ color: 'var(--primary-500)' }} />
              {t('treatment.safetyTitle')}
            </h3>
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', marginBottom: 'var(--space-3)' }}>
              {t('treatment.safetyHint')}
            </p>

            <form onSubmit={handleSafetyCheck} style={{ display: 'flex', gap: 'var(--space-2)' }}>
              <input
                type="text"
                className="input"
                placeholder={t('treatment.safetyPlaceholder')}
                aria-label={t('treatment.safetyTitle')}
                value={safetyQuery}
                onChange={(e) => setSafetyQuery(e.target.value)}
                style={{ fontSize: 'var(--text-xs)' }}
              />
              <button type="submit" className="btn btn-secondary btn-sm" disabled={checkingSafety} title={t('treatment.safetySearch')} aria-label={t('treatment.safetySearch')}>
                <FiSearch />
              </button>
            </form>

            {safetyResult && (
              <div className="animate-fade-in" style={{
                marginTop: 'var(--space-3)',
                padding: 'var(--space-3)',
                borderRadius: 'var(--radius-md)',
                backgroundColor: safetyResult.is_banned ? 'rgba(239, 68, 68, 0.1)' : 'rgba(34, 197, 94, 0.1)',
                border: `1px solid ${safetyResult.is_banned ? 'var(--danger-500)' : 'var(--primary-500)'}`,
                fontSize: 'var(--text-xs)'
              }}>
                <div style={{ fontWeight: 700, color: safetyResult.is_banned ? 'var(--danger-500)' : 'var(--primary-500)' }}>
                  {safetyResult.chemical}: {statusText(safetyResult.status)}
                </div>
                {safetyResult.reason && (
                  <div style={{ marginTop: '2px', color: 'var(--text-secondary)' }}>
                    {tx(safetyResult.reason)}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Prescribed Remedies & Dynamic Tank Dosage Card */}
        {prescription ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
            {/* Stage-Specific Safety Alerts */}
            {prescription.match_found !== false && prescription.safety_alerts && prescription.safety_alerts.length > 0 && (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
                {prescription.safety_alerts.map((alert, idx) => (
                  <div
                    key={idx}
                    className="animate-fade-in-down"
                    style={{
                      padding: 'var(--space-3) var(--space-4)',
                      borderRadius: 'var(--radius-lg)',
                      backgroundColor: alert.includes('FLOWERING') ? 'rgba(245, 158, 11, 0.12)' : 'rgba(239, 68, 68, 0.12)',
                      border: alert.includes('FLOWERING') ? '1px solid var(--accent-500)' : '1px solid var(--danger-500)',
                      color: alert.includes('FLOWERING') ? 'var(--accent-700)' : 'var(--danger-600)',
                      fontSize: 'var(--text-xs)',
                      lineHeight: 1.5,
                      fontWeight: 500,
                    }}
                  >
                    {tx(alert)}
                  </div>
                ))}
              </div>
            )}

            {/* No matching product: never show the list's default chemical as if it were a prescription */}
            {prescription.match_found === false && (
              <div className="card" role="status" style={{ border: '1px solid var(--accent-500)', fontSize: 'var(--text-sm)', lineHeight: 1.6 }}>
                <strong>{t('treatment.noMatch', { disease: prescription.disease })}</strong>{' '}
                {t('treatment.noMatchHelp')}
              </div>
            )}

            {prescription.match_found !== false && prescription.crop_listed === false && (
              <div role="alert" style={{
                padding: 'var(--space-3)', borderRadius: 'var(--radius-md)', backgroundColor: 'rgba(245, 158, 11, 0.1)',
                border: '1px solid var(--accent-500)', color: 'var(--accent-700)', fontSize: 'var(--text-xs)', lineHeight: 1.5, fontWeight: 500,
              }}>
                {t('treatment.cropNotListed', { chemical: prescription.chemical_remedy.name, crop: tx(prescription.crop) })}
              </div>
            )}

            {/* Prescribed Chemical Remedy with Tank Dosage */}
            {prescription.match_found !== false && (
            <div className="card" style={{ border: '1px solid var(--border-focus)', display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                <div>
                  <span className="badge badge-success">{t('treatment.certified')}</span>
                  <h3 style={{ fontSize: 'var(--text-xl)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
                    {prescription.chemical_remedy.name}
                  </h3>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                    {t('treatment.activeIngredient')} <strong>{prescription.chemical_remedy.active_ingredient}</strong> • {t('treatment.type')} {tx(prescription.chemical_remedy.type)}
                  </div>
                </div>

                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('treatment.frac')}</div>
                  <div style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--primary-500)' }}>
                    {prescription.chemical_remedy.frac_code}
                  </div>
                </div>
              </div>

              {/* Tank Dosage Highlight Card */}
              <div style={{
                padding: 'var(--space-4)',
                borderRadius: 'var(--radius-xl)',
                background: 'linear-gradient(135deg, rgba(34, 197, 94, 0.1) 0%, rgba(245, 158, 11, 0.08) 100%)',
                border: '1px solid rgba(34, 197, 94, 0.25)',
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                flexWrap: 'wrap',
                gap: 'var(--space-3)'
              }}>
                <div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', textTransform: 'uppercase', fontWeight: 700 }}>
                    {t('treatment.tankDosage', { n: prescription.tank_capacity_litres })}
                  </div>
                  <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 900, color: 'var(--primary-500)', marginTop: '2px' }}>
                    {prescription.chemical_remedy.tank_dosage_text}
                  </div>
                </div>

                <div style={{ display: 'flex', gap: 'var(--space-4)', fontSize: 'var(--text-xs)' }}>
                  <div>
                    <span style={{ color: 'var(--text-tertiary)' }}>{t('treatment.ratePerLitre')}</span>
                    <div style={{ fontWeight: 700 }}>{prescription.chemical_remedy.dosage_per_litre}</div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-tertiary)' }}>{t('treatment.ratePerAcre')}</span>
                    <div style={{ fontWeight: 700 }}>{prescription.chemical_remedy.dosage_per_acre}</div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-tertiary)' }}>{t('treatment.phi')}</span>
                    <div style={{ fontWeight: 700, color: 'var(--accent-500)' }}>{t('treatment.days', { n: prescription.chemical_remedy.pre_harvest_interval_days })}</div>
                  </div>
                </div>
              </div>

              {/* Precautions */}
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                <strong>{t('treatment.instructions')}</strong> {tx(prescription.chemical_remedy.precautions)}
              </div>
            </div>
            )}

            {/* Certified Bio-Organic Alternative (only when one actually matches) */}
            {prescription.organic_match_found !== false && (
            <div className="card" style={{ backgroundColor: 'var(--bg-tertiary)', display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                  <RiLeafLine style={{ color: 'var(--primary-500)', fontSize: '1.25rem' }} />
                  <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>
                    {t('treatment.organicTitle', { name: prescription.organic_remedy.name })}
                  </h3>
                </div>
                <span className="badge badge-success">{tx(prescription.organic_remedy.safety_category)}</span>
              </div>

              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                <div><strong>{t('treatment.formulation')}</strong> {tx(prescription.organic_remedy.type)}</div>
                <div><strong>{t('treatment.dosage')}</strong> {prescription.organic_remedy.dosage}</div>
                <div><strong>{t('treatment.mechanism')}</strong> {tx(prescription.organic_remedy.benefits)}</div>
                <div><strong>{t('treatment.organicWait')}</strong> {t('treatment.organicDays', { n: prescription.organic_remedy.pre_harvest_interval_days })}</div>
              </div>
            </div>
            )}

            {/* Standard Personal Protective Equipment (PPE) Guidelines */}
            <div className="card" style={{ padding: 'var(--space-4)' }}>
              <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 'var(--space-2)' }}>
                {t('treatment.ppeTitle')}
              </div>
              <ul style={{ paddingLeft: 'var(--space-4)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {prescription.general_ppe.map((rule, idx) => (
                  <li key={idx}>{tx(rule)}</li>
                ))}
              </ul>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
};
