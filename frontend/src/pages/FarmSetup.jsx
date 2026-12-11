import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useFarmStore } from '../store/useFarmStore';
import toast from 'react-hot-toast';
import { FiMapPin, FiSave, FiPlus, FiCheck } from 'react-icons/fi';
import { Tx, useT } from '../i18n';

export const FarmSetup = () => {
  const { farms, activeFarm, createFarm, setActiveFarm, loading } = useFarmStore();
  const navigate = useNavigate();
  const t = useT();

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
      toast.error(t('farm.nameRequired'));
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
      toast.success(t('farm.saved'));
      navigate('/');
    } else {
      toast.error(res.message);
    }
  };

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      <div>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800 }}>
          {t('farm.title')}
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
          {t('farm.intro')}
        </p>
      </div>

      {/* Existing Farms List */}
      {farms.length > 0 && (
        <div className="card">
          <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, marginBottom: 'var(--space-3)' }}>
            {t('farm.yourFarms')}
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
                        <FiCheck /> {t('farm.active')}
                      </span>
                    )}
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                    {f.district ? `${f.district}, ${f.state || ''}` : t('farm.locationUnlisted')} • {t('farm.acres', { n: f.area_acres || 0 })}
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>
                    {t('farm.soilLine')} {f.soil_type ? <Tx>{f.soil_type}</Tx> : t('farm.unknown')} (pH: {f.soil_ph || t('farm.na')})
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
          <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{t('farm.addTitle')}</h2>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
          {/* Input limits (maxLength, min) mirror FarmCreate in backend/app/schemas/__init__.py;
              keep them in sync so the browser flags bad values before the server rejects them. */}
          {/* General Information */}
          <div>
            <h3 style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--primary-500)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-3)' }}>
              {t('farm.sectionGeneral')}
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-4)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="name">{t('farm.farmName')}</label>
                <input
                  id="name"
                  name="name"
                  type="text"
                  className="input"
                  placeholder={t('farm.egFarmName')}
                  value={formData.name}
                  onChange={handleChange}
                  required
                  maxLength={255}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="area_acres">{t('farm.area')}</label>
                <input
                  id="area_acres"
                  name="area_acres"
                  type="number"
                  step="0.1"
                  min="0"
                  className="input"
                  placeholder={t('farm.eg', { value: '5.5' })}
                  value={formData.area_acres}
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="district">{t('farm.district')}</label>
                <input
                  id="district"
                  name="district"
                  type="text"
                  className="input"
                  placeholder={t('farm.eg', { value: 'Nashik' })}
                  value={formData.district}
                  onChange={handleChange}
                  maxLength={100}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="state">{t('farm.state')}</label>
                <input
                  id="state"
                  name="state"
                  type="text"
                  className="input"
                  placeholder={t('farm.eg', { value: 'Maharashtra' })}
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
              {t('farm.sectionSoil')}
            </h3>
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginBottom: 'var(--space-3)' }}>
              {t('farm.soilOptional')}
            </p>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 'var(--space-4)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="soil_type">{t('farm.soilType')}</label>
                <select id="soil_type" name="soil_type" className="input" value={formData.soil_type} onChange={handleChange}>
                  <option value="">{t('farm.notKnown')}</option>
                  <option value="Black Soil">{t('farm.soils.black')}</option>
                  <option value="Red Soil">{t('farm.soils.red')}</option>
                  <option value="Alluvial Soil">{t('farm.soils.alluvial')}</option>
                  <option value="Clay Loam">{t('farm.soils.clayLoam')}</option>
                  <option value="Sandy Loam">{t('farm.soils.sandyLoam')}</option>
                  <option value="Laterite Soil">{t('farm.soils.laterite')}</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="soil_ph">{t('farm.soilPh')}</label>
                <input
                  id="soil_ph"
                  name="soil_ph"
                  type="number"
                  step="0.1"
                  min="0"
                  max="14"
                  className="input"
                  value={formData.soil_ph}
                  placeholder={t('farm.eg', { value: '6.8' })}
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="nitrogen">{t('farm.nitrogen')}</label>
                <input
                  id="nitrogen"
                  name="nitrogen"
                  type="number"
                  step="1"
                  min="0"
                  className="input"
                  value={formData.nitrogen}
                  placeholder={t('farm.eg', { value: '240' })}
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="phosphorus">{t('farm.phosphorus')}</label>
                <input
                  id="phosphorus"
                  name="phosphorus"
                  type="number"
                  step="1"
                  min="0"
                  className="input"
                  value={formData.phosphorus}
                  placeholder={t('farm.eg', { value: '15' })}
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="potassium">{t('farm.potassium')}</label>
                <input
                  id="potassium"
                  name="potassium"
                  type="number"
                  step="1"
                  min="0"
                  className="input"
                  value={formData.potassium}
                  placeholder={t('farm.eg', { value: '180' })}
                  onChange={handleChange}
                />
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="organic_carbon">{t('farm.organicCarbon')}</label>
                <input
                  id="organic_carbon"
                  name="organic_carbon"
                  type="number"
                  step="0.01"
                  min="0"
                  className="input"
                  value={formData.organic_carbon}
                  placeholder={t('farm.eg', { value: '0.5' })}
                  onChange={handleChange}
                />
              </div>
            </div>
          </div>

          {/* Water & Irrigation */}
          <div>
            <h3 style={{ fontSize: 'var(--text-sm)', fontWeight: 700, color: 'var(--primary-500)', textTransform: 'uppercase', letterSpacing: '0.05em', marginBottom: 'var(--space-3)' }}>
              {t('farm.sectionWater')}
            </h3>
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-4)' }}>
              <div className="input-group">
                <label className="input-label" htmlFor="water_source">{t('farm.waterSource')}</label>
                <select id="water_source" name="water_source" className="input" value={formData.water_source} onChange={handleChange}>
                  <option value="">{t('farm.notSpecified')}</option>
                  <option value="Borewell">{t('farm.water.borewell')}</option>
                  <option value="Open Well">{t('farm.water.openWell')}</option>
                  <option value="Canal">{t('farm.water.canal')}</option>
                  <option value="River/Stream">{t('farm.water.river')}</option>
                  <option value="Rainfed">{t('farm.water.rainfedOnly')}</option>
                </select>
              </div>

              <div className="input-group">
                <label className="input-label" htmlFor="irrigation_type">{t('farm.irrigationMethod')}</label>
                <select id="irrigation_type" name="irrigation_type" className="input" value={formData.irrigation_type} onChange={handleChange}>
                  <option value="">{t('farm.notSpecified')}</option>
                  <option value="Drip">{t('farm.irrigation.drip')}</option>
                  <option value="Sprinkler">{t('farm.irrigation.sprinkler')}</option>
                  <option value="Flood">{t('farm.irrigation.flood')}</option>
                  <option value="Rainfed">{t('farm.irrigation.rainfed')}</option>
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
              {loading ? <span className="spinner" /> : <><FiSave /> {t('farm.save')}</>}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
