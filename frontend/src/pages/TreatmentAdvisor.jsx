import React, { useState, useEffect } from 'react';
import api from '../services/api';
import toast from 'react-hot-toast';
import { getErrorMessage } from '../services/errors';
import { 
  FiShield, FiAlertTriangle, FiCheckCircle, FiSearch, 
  FiDroplet, FiClock, FiCheck, FiInfo, FiLayers, FiAlertOctagon 
} from 'react-icons/fi';
import { RiMedicineBottleLine, RiPlantLine, RiLeafLine } from 'react-icons/ri';

export const TreatmentAdvisor = () => {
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
      toast.error(getErrorMessage(err, 'Failed to generate treatment prescription'));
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
      toast.error(getErrorMessage(err, 'Safety verification failed.'));
    } finally {
      setCheckingSafety(false);
    }
  };

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-3)' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <span className="badge badge-success">Decision Engine 3 Active</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              CIBRC Approved Whitelist • Banned Chemical Guardrails
            </span>
          </div>
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800, marginTop: 'var(--space-1)' }}>
            Pesticide & Disease Treatment Engine
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
            Prescribes certified chemical and bio-organic remedies, calculates sprayer tank dosages, and alerts against banned substances.
          </p>
        </div>

        <button
          onClick={() => setShowBannedModal(!showBannedModal)}
          className="btn btn-secondary btn-sm"
          style={{ color: 'var(--danger-500)', border: '1px solid rgba(239, 68, 68, 0.3)' }}
        >
          <FiAlertOctagon /> {showBannedModal ? 'Hide Banned List' : 'View Prohibited Chemicals'}
        </button>
      </div>

      {/* Banned Chemicals Reference Card */}
      {showBannedModal && (
        <div className="card animate-fade-in" style={{ backgroundColor: 'rgba(239, 68, 68, 0.05)', border: '1px solid var(--danger-500)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, color: 'var(--danger-500)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <FiAlertOctagon /> Banned / Severely Restricted Agro-Chemicals Guardrail List
            </h2>
            <button onClick={() => setShowBannedModal(false)} className="btn btn-ghost btn-sm">Close</button>
          </div>
          <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-3)' }}>
            AgriMind AI enforces strict ethical safety filters. These dangerous substances are prohibited to prevent crop destruction, human poisoning, and soil sterilization:
          </p>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-3)' }}>
            {bannedList.map((item, i) => (
              <div key={i} style={{ padding: 'var(--space-3)', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-md)', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
                <div style={{ fontWeight: 700, fontSize: 'var(--text-sm)', color: 'var(--danger-500)' }}>{item.chemical}</div>
                <div style={{ fontSize: 'var(--text-xs)', fontWeight: 600, color: 'var(--text-primary)', marginTop: '2px' }}>{item.status}</div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginTop: '4px', lineHeight: 1.4 }}>{item.reason}</div>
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
              Diagnosis to Treatment Matcher
            </h2>

            <form onSubmit={(e) => { e.preventDefault(); fetchPrescription(); }} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="crop">Target Crop</label>
                <select id="crop" name="crop" className="input" value={formData.crop} onChange={handleFormChange}>
                  <option value="Tomato">Tomato</option>
                  <option value="Potato">Potato</option>
                  <option value="Apple">Apple</option>
                  <option value="Grape">Grape</option>
                  <option value="Bell Pepper">Bell Pepper (Chilli)</option>
                  <option value="Corn (Maize)">Corn (Maize)</option>
                  <option value="Pomegranate">Pomegranate</option>
                  <option value="Citrus">Citrus (Orange)</option>
                  <option value="Cotton">Cotton</option>
                  <option value="Rice">Rice (Paddy)</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="disease_or_pest">Pathogen or Pest</label>
                <select id="disease_or_pest" name="disease_or_pest" className="input" value={formData.disease_or_pest} onChange={handleFormChange}>
                  <option value="Early Blight">Early Blight</option>
                  <option value="Late Blight">Late Blight (Emergency)</option>
                  <option value="Bacterial Spot">Bacterial Spot</option>
                  <option value="Powdery Mildew">Powdery Mildew</option>
                  <option value="Two-Spotted Spider Mites">Two-Spotted Spider Mites</option>
                  <option value="Whiteflies">Whiteflies (TYLCV vector)</option>
                  <option value="Black Rot">Black Rot</option>
                  <option value="Apple Scab">Apple Scab</option>
                  <option value="Septoria Leaf Spot">Septoria Leaf Spot</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="growth_stage">Current Growth Stage</label>
                <select id="growth_stage" name="growth_stage" className="input" value={formData.growth_stage} onChange={handleFormChange}>
                  <option value="Seedling / Nursery">Seedling / Nursery</option>
                  <option value="Vegetative">Vegetative Growth</option>
                  <option value="Flowering">Flowering / Bloom (Pollinators Active)</option>
                  <option value="Fruiting">Fruiting / Pod Development</option>
                  <option value="Near Harvest">Near Harvest / Maturity (Residue Critical)</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="tank_capacity_litres">
                  Sprayer Tank Capacity: <strong>{formData.tank_capacity_litres} Litres</strong>
                </label>
                <select id="tank_capacity_litres" name="tank_capacity_litres" className="input" value={formData.tank_capacity_litres} onChange={handleFormChange}>
                  <option value={15}>15 Litres (Standard Backpack Knapsack)</option>
                  <option value={20}>20 Litres (Large Battery Sprayer)</option>
                  <option value={100}>100 Litres (Power / Trolley Sprayer)</option>
                  <option value={200}>200 Litres (Tractor-Mounted Barrel)</option>
                </select>
              </div>

              <button
                type="submit"
                className="btn btn-primary btn-lg"
                disabled={loading}
                style={{ width: '100%', marginTop: 'var(--space-2)' }}
              >
                {loading ? <span className="spinner" /> : <><RiMedicineBottleLine /> Calculate Dosage & Remedy</>}
              </button>
            </form>
          </div>

          {/* Quick Chemical Safety Verification Checker */}
          <div className="card">
            <h3 style={{ fontSize: 'var(--text-sm)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-2)' }}>
              <FiShield style={{ color: 'var(--primary-500)' }} />
              Quick Chemical Safety Check
            </h3>
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', marginBottom: 'var(--space-3)' }}>
              Enter any pesticide brand or chemical to verify if it is banned or certified in India:
            </p>

            <form onSubmit={handleSafetyCheck} style={{ display: 'flex', gap: 'var(--space-2)' }}>
              <input
                type="text"
                className="input"
                placeholder="e.g. Endosulfan, Mancozeb"
                value={safetyQuery}
                onChange={(e) => setSafetyQuery(e.target.value)}
                style={{ fontSize: 'var(--text-xs)' }}
              />
              <button type="submit" className="btn btn-secondary btn-sm" disabled={checkingSafety}>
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
                  {safetyResult.chemical}: {safetyResult.status}
                </div>
                {safetyResult.reason && (
                  <div style={{ marginTop: '2px', color: 'var(--text-secondary)' }}>
                    {safetyResult.reason}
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
                    {alert}
                  </div>
                ))}
              </div>
            )}

            {/* No matching product: never show the list's default chemical as if it were a prescription */}
            {prescription.match_found === false && (
              <div className="card" role="status" style={{ border: '1px solid var(--accent-500)', fontSize: 'var(--text-sm)', lineHeight: 1.6 }}>
                <strong>No approved chemical in AgriMind's reference matches “{prescription.disease}”.</strong>{' '}
                No chemical or dose is given. Type the full disease or pest name (for example “Early Blight”,
                “Powdery Mildew” or “Whiteflies”). Do not guess a chemical. If a spray is needed, ask your local
                Krishi Vigyan Kendra (KVK) or agriculture officer.
              </div>
            )}

            {prescription.match_found !== false && prescription.crop_listed === false && (
              <div role="alert" style={{
                padding: 'var(--space-3)', borderRadius: 'var(--radius-md)', backgroundColor: 'rgba(245, 158, 11, 0.1)',
                border: '1px solid var(--accent-500)', color: 'var(--accent-700)', fontSize: 'var(--text-xs)', lineHeight: 1.5, fontWeight: 500,
              }}>
                ⚠️ AgriMind's record for {prescription.chemical_remedy.name} does not list {prescription.crop}.
                Use it only if the product label lists this crop; otherwise consult your local KVK.
              </div>
            )}

            {/* Prescribed Chemical Remedy with Tank Dosage */}
            {prescription.match_found !== false && (
            <div className="card" style={{ border: '1px solid var(--border-focus)', display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-2)' }}>
                <div>
                  <span className="badge badge-success">CIBRC Certified Chemical Remedy</span>
                  <h3 style={{ fontSize: 'var(--text-xl)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '4px' }}>
                    {prescription.chemical_remedy.name}
                  </h3>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                    Active Ingredient: <strong>{prescription.chemical_remedy.active_ingredient}</strong> • Type: {prescription.chemical_remedy.type}
                  </div>
                </div>

                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>FRAC Resistance Code</div>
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
                    Sprayer Tank Dosage ({prescription.tank_capacity_litres} Litres)
                  </div>
                  <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 900, color: 'var(--primary-500)', marginTop: '2px' }}>
                    {prescription.chemical_remedy.tank_dosage_text}
                  </div>
                </div>

                <div style={{ display: 'flex', gap: 'var(--space-4)', fontSize: 'var(--text-xs)' }}>
                  <div>
                    <span style={{ color: 'var(--text-tertiary)' }}>Rate / Litre:</span>
                    <div style={{ fontWeight: 700 }}>{prescription.chemical_remedy.dosage_per_litre}</div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-tertiary)' }}>Rate / Acre:</span>
                    <div style={{ fontWeight: 700 }}>{prescription.chemical_remedy.dosage_per_acre}</div>
                  </div>
                  <div>
                    <span style={{ color: 'var(--text-tertiary)' }}>Pre-Harvest Interval:</span>
                    <div style={{ fontWeight: 700, color: 'var(--accent-500)' }}>{prescription.chemical_remedy.pre_harvest_interval_days} Days</div>
                  </div>
                </div>
              </div>

              {/* Precautions */}
              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                <strong>Application Instructions:</strong> {prescription.chemical_remedy.precautions}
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
                    Bio-Organic Alternative: {prescription.organic_remedy.name}
                  </h3>
                </div>
                <span className="badge badge-success">{prescription.organic_remedy.safety_category}</span>
              </div>

              <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                <div><strong>Formulation:</strong> {prescription.organic_remedy.type}</div>
                <div><strong>Standard Dosage:</strong> {prescription.organic_remedy.dosage}</div>
                <div><strong>Biological Mechanism:</strong> {prescription.organic_remedy.benefits}</div>
                <div><strong>Pre-Harvest Waiting Period:</strong> {prescription.organic_remedy.pre_harvest_interval_days} Days (Zero Chemical Residue)</div>
              </div>
            </div>
            )}

            {/* Standard Personal Protective Equipment (PPE) Guidelines */}
            <div className="card" style={{ padding: 'var(--space-4)' }}>
              <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 'var(--space-2)' }}>
                Certified Sprayer Safety & PPE Guidelines
              </div>
              <ul style={{ paddingLeft: 'var(--space-4)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: '4px' }}>
                {prescription.general_ppe.map((rule, idx) => (
                  <li key={idx}>{rule}</li>
                ))}
              </ul>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );
};
