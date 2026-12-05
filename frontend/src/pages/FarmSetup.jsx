import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useFarmStore } from '../store/useFarmStore';
import toast from 'react-hot-toast';
import { FiMapPin, FiSave, FiPlus, FiCheck } from 'react-icons/fi';

export const FarmSetup = () => {
  const { farms, activeFarm, createFarm, setActiveFarm, loading } = useFarmStore();
  const navigate = useNavigate();

  const [formData, setFormData] = useState({
    name: '',
    area_acres: '',
    district: '',
    state: '',
    address: '',
    // No defaults for soil or water: a made-up value would be treated as the farm's real data.
    soil_type: '',
    soil_ph: '',
    nitrogen: '',
    phosphorus: '',
    potassium: '',
    organic_carbon: '',
    water_source: '',
    irrigation_type: '',
  });

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!formData.name) {
      toast.error('Please provide a name for your farm.');
      return;
    }

    const payload = {
      ...formData,
      soil_type: formData.soil_type || null,
      water_source: formData.water_source || null,
      irrigation_type: formData.irrigation_type || null,
      area_acres: formData.area_acres ? parseFloat(formData.area_acres) : null,
      soil_ph: formData.soil_ph ? parseFloat(formData.soil_ph) : null,
      nitrogen: formData.nitrogen ? parseFloat(formData.nitrogen) : null,
      phosphorus: formData.phosphorus ? parseFloat(formData.phosphorus) : null,
      potassium: formData.potassium ? parseFloat(formData.potassium) : null,
      organic_carbon: formData.organic_carbon ? parseFloat(formData.organic_carbon) : null,
    };

    const res = await createFarm(payload);
    if (res.success) {
      toast.success('Farm profile configured successfully!');
      navigate('/');
    } else {
      toast.error(res.message);
    }
  };

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      <div>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800 }}>
          Farm Profiles & Soil Health Parameters
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
          Configuring your soil and farm profile allows AgriMind AI to provide hyper-accurate crop recommendations, 
          fertilizer schedules, and irrigation intelligence.
        </p>
      </div>

      {/* Existing Farms List */}
      {farms.length > 0 && (
        <div className="card">
          <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, marginBottom: 'var(--space-3)' }}>
            Your Configured Farms
          </h2>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-3)' }}>
            {farms.map((f) => {
              const isSelected = activeFarm?.id === f.id;
              return (
                <div
                  key={f.id}
                  onClick={() => setActiveFarm(f)}
                  style={{
                    padding: 'var(--space-4)',
                    borderRadius: 'var(--radius-lg)',
                    border: isSelected ? '2px solid var(--primary-500)' : '1px solid var(--border-primary)',
                    backgroundColor: isSelected ? 'var(--bg-card-hover)' : 'var(--bg-tertiary)',
                    cursor: 'pointer',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 'var(--space-2)'
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontWeight: 700, fontSize: 'var(--text-sm)' }}>{f.name}</span>
                    {isSelected && (
                      <span className="badge badge-success" style={{ display: 'flex', alignItems: 'center', gap: '2px' }}>
                        <FiCheck /> Active
                      </span>
                    )}
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                    {f.district ? `${f.district}, ${f.state || ''}` : 'Location unlisted'} • {f.area_acres || 0} Acres
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>
                    Soil: {f.soil_type || 'Unknown'} (pH: {f.soil_ph || 'N/A'})
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Add/Setup New Farm Form */}
      <div className="card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-4)' }}>
          <FiPlus style={{ color: 'var(--primary-500)', fontSize: '1.25rem' }} />
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>Add New Farm Profile</h2>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Input limits (maxLength, min) mirror FarmCreate in backend/app/schemas/__init__.py;
              keep them in sync so the browser flags bad values before the server rejects them. */}
          {/* General Information */}
          <div>
            <h3 style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--primary-500)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-3)' }}>
              1. General Details
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-4)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="name">Farm Name *</label>
                <input
                  id="name"
                  name="name"
                  type="text"
                  className="input"
                  placeholder="e.g. Green Valley Plot #1"
                  value={formData.name}
                  onChange={handleChange}
                  required
                  maxLength={255}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="area_acres">Farm Area (Acres)</label>
                <input
                  id="area_acres"
                  name="area_acres"
                  type="number"
                  step="0.1"
                  min="0"
                  className="input"
                  placeholder="e.g. 5.5"
                  value={formData.area_acres}
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="district">District / Region</label>
                <input
                  id="district"
                  name="district"
                  type="text"
                  className="input"
                  placeholder="e.g. Nashik"
                  value={formData.district}
                  onChange={handleChange}
                  maxLength={100}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="state">State</label>
                <input
                  id="state"
                  name="state"
                  type="text"
                  className="input"
                  placeholder="e.g. Maharashtra"
                  value={formData.state}
                  onChange={handleChange}
                  maxLength={100}
                />
              </div>
            </div>
          </div>

          {/* Soil Parameters */}
          <div>
            <h3 style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--primary-500)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-3)' }}>
              2. Soil Health & Chemistry (From Soil Health Card or Lab Test)
            </h3>
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-3)' }}>
              Optional. Leave a value blank if you have no soil test; AgriMind will then say the advice uses standard values.
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="soil_type">Soil Type</label>
                <select id="soil_type" name="soil_type" className="input" value={formData.soil_type} onChange={handleChange}>
                  <option value="">Not known</option>
                  <option value="Black Soil">Black Cotton Soil</option>
                  <option value="Red Soil">Red Soil</option>
                  <option value="Alluvial Soil">Alluvial Soil</option>
                  <option value="Clay Loam">Clay Loam</option>
                  <option value="Sandy Loam">Sandy Loam</option>
                  <option value="Laterite Soil">Laterite Soil</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="soil_ph">Soil pH (0 - 14)</label>
                <input
                  id="soil_ph"
                  name="soil_ph"
                  type="number"
                  step="0.1"
                  min="0"
                  max="14"
                  className="input"
                  value={formData.soil_ph}
                  placeholder="e.g. 6.8"
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="nitrogen">Nitrogen (N) kg/ha</label>
                <input
                  id="nitrogen"
                  name="nitrogen"
                  type="number"
                  step="1"
                  min="0"
                  className="input"
                  value={formData.nitrogen}
                  placeholder="e.g. 240"
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="phosphorus">Phosphorus (P) kg/ha</label>
                <input
                  id="phosphorus"
                  name="phosphorus"
                  type="number"
                  step="1"
                  min="0"
                  className="input"
                  value={formData.phosphorus}
                  placeholder="e.g. 15"
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="potassium">Potassium (K) kg/ha</label>
                <input
                  id="potassium"
                  name="potassium"
                  type="number"
                  step="1"
                  min="0"
                  className="input"
                  value={formData.potassium}
                  placeholder="e.g. 180"
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="organic_carbon">Organic Carbon (%)</label>
                <input
                  id="organic_carbon"
                  name="organic_carbon"
                  type="number"
                  step="0.01"
                  min="0"
                  className="input"
                  value={formData.organic_carbon}
                  placeholder="e.g. 0.5"
                  onChange={handleChange}
                />
              </div>
            </div>
          </div>

          {/* Water & Irrigation */}
          <div>
            <h3 style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--primary-500)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-3)' }}>
              3. Water & Irrigation System
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-4)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="water_source">Primary Water Source</label>
                <select id="water_source" name="water_source" className="input" value={formData.water_source} onChange={handleChange}>
                  <option value="">Not specified</option>
                  <option value="Borewell">Borewell</option>
                  <option value="Open Well">Open Well</option>
                  <option value="Canal">Canal Irrigation</option>
                  <option value="River/Stream">River / Stream</option>
                  <option value="Rainfed">Rainfed Only</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="irrigation_type">Irrigation Method</label>
                <select id="irrigation_type" name="irrigation_type" className="input" value={formData.irrigation_type} onChange={handleChange}>
                  <option value="">Not specified</option>
                  <option value="Drip">Drip Irrigation (Micro-irrigation)</option>
                  <option value="Sprinkler">Sprinkler Irrigation</option>
                  <option value="Flood">Flood / Furrow Irrigation</option>
                  <option value="Rainfed">Rainfed</option>
                </select>
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 'var(--space-3)' }}>
            <button
              type="submit"
              className="btn btn-primary btn-lg"
              disabled={loading}
            >
              {loading ? <span className="spinner" /> : <><FiSave /> Save Farm Profile</>}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
