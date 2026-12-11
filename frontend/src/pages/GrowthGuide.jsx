import React, { useState, useEffect, useMemo } from 'react';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import toast from 'react-hot-toast';
import { 
  FiCalendar, FiCheckCircle, FiClock, FiAlertTriangle, 
  FiDroplet, FiZap, FiInfo, FiLayers, FiMapPin, FiChevronRight 
} from 'react-icons/fi';
import { RiSeedlingLine, RiPlantLine, RiMedicineBottleLine } from 'react-icons/ri';
import { useT, useLanguage, useTx } from '../i18n';

const DATE_LOCALES = { en: 'en-IN', hi: 'hi-IN', mr: 'mr-IN' };

export const GrowthGuide = () => {
  const t = useT();
  const dateLocale = DATE_LOCALES[useLanguage()];
  const [crop, setCrop] = useState('tomato');
  // Default sowing date: today (local date), until the farmer picks the real one.
  const [sowingDate, setSowingDate] = useState(() => new Date().toLocaleDateString('en-CA'));
  const [loading, setLoading] = useState(false);
  const [schedule, setSchedule] = useState(null);
  const [selectedStageIndex, setSelectedStageIndex] = useState(0);

  const fetchSchedule = async (selectedCrop, selectedDate) => {
    setLoading(true);
    try {
      const res = await api.post('/growth-guide/schedule', {
        crop: selectedCrop || crop,
        sowing_date: selectedDate || sowingDate,
      });
      setSchedule(res.data);
      // Auto-select active stage index
      const activeIdx = res.data.stages.findIndex(s => s.is_current);
      setSelectedStageIndex(activeIdx >= 0 ? activeIdx : 0);
    } catch (err) {
      toast.error(getErrorMessage(err, t('growthGuide.loadFailed')));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load from the API
    fetchSchedule(crop, sowingDate);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- runs once on mount; later loads come from the change handlers
  }, []);

  const handleCropChange = (e) => {
    const newCrop = e.target.value;
    setCrop(newCrop);
    fetchSchedule(newCrop, sowingDate);
  };

  const handleDateChange = (e) => {
    const newDate = e.target.value;
    setSowingDate(newDate);
    fetchSchedule(crop, newDate);
  };

  const activeStage = schedule?.stages?.[selectedStageIndex];

  // Engine text (stage names and the selected stage's advice), translated in one batch.
  const engineTexts = useMemo(() => [
    ...(schedule?.stages || []).map((s) => s.stage_name),
    schedule?.current_stage?.stage_name,
    schedule?.current_stage?.duration_text,
    activeStage?.irrigation_guidelines,
    activeStage?.fertilizer_plan,
    activeStage?.pest_vigilance,
    activeStage?.common_mistakes_to_avoid,
    ...(activeStage?.key_activities || []),
  ].map((s) => s ?? ''), [schedule, activeStage]);
  const engineOut = useTx(engineTexts);
  const txMap = new Map(engineTexts.map((s, i) => [s, engineOut[i]]));
  const tx = (s) => (s ? txMap.get(s) ?? s : s);
  const fmtDate = (d, opts) => new Date(d).toLocaleDateString(dateLocale, opts);

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-3)' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <span className="badge badge-success">{t('growthGuide.badge')}</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              {t('growthGuide.tagline')}
            </span>
          </div>
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800, marginTop: 'var(--space-1)' }}>
            {t('growthGuide.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
            {t('growthGuide.subtitle')}
          </p>
        </div>

        {/* Quick Sowing Inputs */}
        <div style={{ display: 'flex', gap: 'var(--space-3)', alignItems: 'center', flexWrap: 'wrap' }}>
          <div className="input-group" style={{ minWidth: '160px' }}>
            <label className="input-label" htmlFor="crop-select" style={{ fontSize: 'var(--text-xs)' }}>{t('growthGuide.selectedCrop')}</label>
            <select
              id="crop-select"
              className="input input-sm"
              value={crop}
              onChange={handleCropChange}
            >
              <option value="tomato">{t('growthGuide.crops.tomato')}</option>
              <option value="potato">{t('growthGuide.crops.potato')}</option>
              <option value="rice">{t('growthGuide.crops.rice')}</option>
            </select>
          </div>

          <div className="input-group" style={{ minWidth: '160px' }}>
            <label className="input-label" htmlFor="sowing-date" style={{ fontSize: 'var(--text-xs)' }}>{t('growthGuide.sowingDate')}</label>
            <input
              id="sowing-date"
              type="date"
              className="input input-sm"
              value={sowingDate}
              onChange={handleDateChange}
            />
          </div>
        </div>
      </div>

      {loading && !schedule && (
        <p role="status" style={{ color: 'var(--text-secondary)' }}>{t('growthGuide.loading')}</p>
      )}

      {schedule && (
        <>
          {/* Current Status Overview Card */}
          <div className="card card-glass animate-fade-in-down" style={{
            background: 'linear-gradient(135deg, rgba(34, 197, 94, 0.12) 0%, rgba(56, 189, 248, 0.08) 100%)',
            border: '1px solid rgba(34, 197, 94, 0.25)',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            flexWrap: 'wrap',
            gap: 'var(--space-4)',
          }}>
            <div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-1)' }}>
                <span className="badge badge-success">{t('growthGuide.daysSince', { days: schedule.days_elapsed })}</span>
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                  {t('growthGuide.currentStage')} <strong>{t('growthGuide.stageN', { n: schedule.current_stage?.stage_number })}</strong>
                </span>
              </div>
              <h2 style={{ fontSize: 'var(--text-2xl)', fontWeight: 800, color: 'var(--text-primary)' }}>
                {tx(schedule.current_stage?.stage_name)}
              </h2>
              <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', marginTop: '2px' }}>
                {t('growthGuide.window')} <strong>{fmtDate(schedule.current_stage?.target_start_date)}</strong> {t('growthGuide.to')} <strong>{fmtDate(schedule.current_stage?.target_end_date)}</strong> ({tx(schedule.current_stage?.duration_text)})
              </p>
            </div>

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-3)', fontSize: 'var(--text-xs)' }}>
              <div>
                <span style={{ color: 'var(--text-tertiary)' }}>{t('growthGuide.seedRate')}</span>
                <div style={{ fontWeight: 600 }}>{schedule.seed_rate}</div>
              </div>
              <div>
                <span style={{ color: 'var(--text-tertiary)' }}>{t('growthGuide.spacing')}</span>
                <div style={{ fontWeight: 600 }}>{schedule.spacing}</div>
              </div>
              <div style={{ gridColumn: 'span 2' }}>
                <span style={{ color: 'var(--text-tertiary)' }}>{t('growthGuide.varieties')}</span>
                <div style={{ fontWeight: 600 }}>{schedule.recommended_varieties?.join(', ')}</div>
              </div>
            </div>
          </div>

          {/* Interactive Visual Stepper Timeline */}
          <div className="card" style={{ padding: 'var(--space-4)' }}>
            <div style={{ fontSize: 'var(--text-xs)', fontWeight: 700, color: 'var(--text-tertiary)', textTransform: 'uppercase', marginBottom: 'var(--space-3)' }}>
              {t('growthGuide.timeline')}
            </div>

            <div style={{
              display: 'grid',
              gridTemplateColumns: `repeat(${schedule.stages.length}, 1fr)`,
              gap: 'var(--space-2)',
              overflowX: 'auto',
            }}>
              {schedule.stages.map((stg, idx) => {
                const isSelected = idx === selectedStageIndex;
                const isCurrent = stg.is_current;
                const isCompleted = stg.status === 'completed';

                return (
                  <button
                    key={stg.stage_number}
                    onClick={() => setSelectedStageIndex(idx)}
                    style={{
                      padding: 'var(--space-3)',
                      borderRadius: 'var(--radius-lg)',
                      border: isSelected ? '2px solid var(--primary-500)' : isCurrent ? '2px dashed var(--accent-500)' : '1px solid var(--border-primary)',
                      backgroundColor: isSelected ? 'var(--bg-card-hover)' : isCompleted ? 'rgba(34, 197, 94, 0.05)' : 'var(--bg-tertiary)',
                      cursor: 'pointer',
                      textAlign: 'left',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 'var(--space-1)',
                      transition: 'all var(--transition-fast)',
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{
                        width: '24px',
                        height: '24px',
                        borderRadius: '50%',
                        backgroundColor: isCompleted ? 'var(--primary-500)' : isCurrent ? 'var(--accent-500)' : 'var(--bg-secondary)',
                        color: isCompleted || isCurrent ? '#fff' : 'var(--text-tertiary)',
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontSize: '0.75rem',
                        fontWeight: 700,
                      }}>
                        {isCompleted ? <FiCheckCircle /> : stg.stage_number}
                      </span>
                      {isCurrent && (
                        <span className="badge badge-warning" style={{ fontSize: '0.65rem' }}>{t('growthGuide.active')}</span>
                      )}
                    </div>

                    <div style={{
                      fontWeight: 700,
                      fontSize: 'var(--text-xs)',
                      color: isSelected ? 'var(--primary-500)' : 'var(--text-primary)',
                      lineHeight: 1.3,
                      marginTop: '4px'
                    }}>
                      {tx(stg.stage_name)}
                    </div>

                    <div style={{ fontSize: '0.7rem', color: 'var(--text-tertiary)' }}>
                      {fmtDate(stg.target_start_date, { month: 'short', day: 'numeric' })} - {fmtDate(stg.target_end_date, { month: 'short', day: 'numeric' })}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Detailed Stage Action Cards */}
          {activeStage && (
            <div className="animate-fade-in" style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(340px, 1fr))', gap: 'var(--space-4)' }}>
              {/* Field Activities Checklist */}
              <div className="card">
                <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-3)' }}>
                  <RiPlantLine style={{ color: 'var(--primary-500)' }} />
                  {t('growthGuide.activities')}
                </h3>
                <ul style={{ paddingLeft: 'var(--space-4)', display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', fontSize: 'var(--text-sm)', color: 'var(--text-secondary)' }}>
                  {activeStage.key_activities.map((act, i) => (
                    <li key={i} style={{ lineHeight: 1.5 }}>{tx(act)}</li>
                  ))}
                </ul>
              </div>

              {/* Irrigation & Water Management */}
              <div className="card">
                <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-3)' }}>
                  <FiDroplet style={{ color: '#38bdf8' }} />
                  {t('growthGuide.irrigation')}
                </h3>
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                  {tx(activeStage.irrigation_guidelines)}
                </p>
              </div>

              {/* Fertilizer & Nutrient Split */}
              <div className="card">
                <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-3)' }}>
                  <FiZap style={{ color: 'var(--accent-500)' }} />
                  {t('growthGuide.fertilizer')}
                </h3>
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                  {tx(activeStage.fertilizer_plan)}
                </p>
              </div>

              {/* Pest & Pathogen Vigilance */}
              <div className="card">
                <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-3)' }}>
                  <RiMedicineBottleLine style={{ color: 'var(--danger-500)' }} />
                  {t('growthGuide.pests')}
                </h3>
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                  {tx(activeStage.pest_vigilance)}
                </p>
              </div>

              {/* Common Mistakes to Avoid */}
              <div className="card" style={{ gridColumn: 'span 2', backgroundColor: 'rgba(239, 68, 68, 0.05)', border: '1px solid rgba(239, 68, 68, 0.2)' }}>
                <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700, color: 'var(--danger-500)', display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-2)' }}>
                  <FiAlertTriangle /> {t('growthGuide.mistakes')}
                </h3>
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-primary)', lineHeight: 1.6 }}>
                  {tx(activeStage.common_mistakes_to_avoid)}
                </p>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
