import React, { useState, useEffect, useMemo } from 'react';
import api from '../services/api';
import { getErrorMessage } from '../services/errors';
import { AuthImage } from '../components/AuthImage';
import { useFarmStore } from '../store/useFarmStore';
import toast from 'react-hot-toast';
import { 
  FiCamera, FiUploadCloud, FiAlertTriangle, FiCheckCircle, 
  FiClock, FiShield, FiThumbsUp, FiThumbsDown, FiInfo, FiRefreshCw 
} from 'react-icons/fi';
import { RiMedicineBottleLine, RiPlantLine } from 'react-icons/ri';
import { useT, useLanguage, useTx } from '../i18n';

const DATE_LOCALES = { en: 'en-IN', hi: 'hi-IN', mr: 'mr-IN' };

export const DiseaseDetection = () => {
  const { activeFarm } = useFarmStore();
  const t = useT();
  const dateLocale = DATE_LOCALES[useLanguage()];

  const [selectedFile, setSelectedFile] = useState(null);
  const [preview, setPreview] = useState(null);
  // Release the previous preview's object URL when it is replaced, and on leaving the page.
  useEffect(() => () => {
    if (preview) URL.revokeObjectURL(preview);
  }, [preview]);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [showClassList, setShowClassList] = useState(false);
  const [supportedClasses, setSupportedClasses] = useState(null);
  const [feedbackSent, setFeedbackSent] = useState(false);

  // Fetch scan history
  const fetchHistory = async () => {
    try {
      const res = await api.get('/disease/history?limit=6');
      setHistory(res.data);
    } catch (err) {
      console.error('Failed to load scan history', err);
    }
  };

  // Fetch supported classes
  const fetchClasses = async () => {
    try {
      const res = await api.get('/disease/classes');
      setSupportedClasses(res.data);
    } catch (err) {
      console.error('Failed to load supported diseases', err);
    }
  };

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load from the API
    fetchHistory();
    fetchClasses();
     
  }, []);

  const handleFileChange = (e) => {
    const file = e.target.files[0];
    if (file) {
      if (file.size > 10 * 1024 * 1024) {
        toast.error(t('diseaseScan.fileTooBig'));
        return;
      }
      setSelectedFile(file);
      setPreview(URL.createObjectURL(file));
      setResult(null);
      setFeedbackSent(false);
    }
  };

  const handleScan = async () => {
    if (!selectedFile) {
      toast.error(t('diseaseScan.selectFirst'));
      return;
    }

    setLoading(true);
    const formData = new FormData();
    formData.append('file', selectedFile);
    if (activeFarm?.id) {
      formData.append('farm_id', activeFarm.id);
    }

    try {
      const res = await api.post('/disease/detect', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      setResult(res.data);
      toast.success(t('diseaseScan.done'));
      fetchHistory(); // Refresh history
    } catch (err) {
      toast.error(getErrorMessage(err, t('diseaseScan.failed')));
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (helpful) => {
    if (!result?.scan_id || feedbackSent) return;
    try {
      await api.post(`/disease/${result.scan_id}/feedback?helpful=${helpful}`);
      setFeedbackSent(true);
      toast.success(helpful ? t('diseaseScan.thanksHelpful') : t('diseaseScan.feedbackRecorded'));
    } catch (err) {
      toast.error(getErrorMessage(err, t('diseaseScan.feedbackFailed')));
    }
  };

  // Engine text (crop and disease names, descriptions, safety text) translated in one batch.
  // Pesticide names, dosages and the scientific name stay as printed.
  const engineTexts = useMemo(() => {
    const list = [];
    if (result) {
      list.push(result.crop, result.disease, result.description, result.escalation_message, result.precautions);
      for (const c of result.top_candidates || []) list.push(c.crop, c.disease);
    }
    for (const scan of history) list.push(scan.crop, scan.disease);
    if (showClassList && supportedClasses?.crops) {
      for (const [crop, diseases] of Object.entries(supportedClasses.crops)) list.push(crop, ...diseases);
    }
    return list.map((x) => x ?? '');
  }, [result, history, showClassList, supportedClasses]);
  const engineOut = useTx(engineTexts);
  const txMap = new Map(engineTexts.map((x, i) => [x, engineOut[i]]));
  const tx = (x) => (x ? txMap.get(x) ?? x : x);

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: 'var(--space-3)' }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <span className="badge badge-success">{t('diseaseScan.badge')}</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>{t('diseaseScan.tagline')}</span>
          </div>
          <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800, marginTop: 'var(--space-1)' }}>
            {t('diseaseScan.title')}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
            {t('diseaseScan.subtitle')}
          </p>
        </div>

        <button
          onClick={() => setShowClassList(!showClassList)}
          className="btn btn-secondary btn-sm"
        >
          <FiInfo /> {showClassList ? t('diseaseScan.hideList') : t('diseaseScan.viewList')}
        </button>
      </div>

      {/* Supported Diseases Modal / Expandable View */}
      {showClassList && supportedClasses && (
        <div className="card animate-fade-in" style={{ backgroundColor: 'var(--bg-tertiary)', border: '1px solid var(--border-focus)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-3)' }}>
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>
              {t('diseaseScan.coveredTitle', { classes: supportedClasses.total_classes, crops: supportedClasses.total_crops })}
            </h2>
            <button onClick={() => setShowClassList(false)} className="btn btn-ghost btn-sm">{t('diseaseScan.close')}</button>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 'var(--space-3)', maxHeight: '280px', overflowY: 'auto' }}>
            {Object.entries(supportedClasses.crops).map(([crop, diseases]) => (
              <div key={crop} style={{ padding: 'var(--space-2) var(--space-3)', backgroundColor: 'var(--bg-card)', borderRadius: 'var(--radius-md)' }}>
                <div style={{ fontWeight: 700, fontSize: 'var(--text-xs)', color: 'var(--primary-500)', textTransform: 'uppercase' }}>
                  {tx(crop)}
                </div>
                <ul style={{ paddingLeft: 'var(--space-4)', fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', marginTop: '4px' }}>
                  {diseases.map((d, i) => (
                    <li key={i}>{tx(d)}</li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Main Diagnostic Workspace */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: 'var(--space-6)' }}>
        {/* Left: Upload & Image Preview Box */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
            <FiCamera style={{ color: 'var(--primary-500)' }} />
            {t('diseaseScan.photoInput')}
          </h2>

          <div
            style={{
              border: '2px dashed var(--border-primary)',
              borderRadius: 'var(--radius-xl)',
              padding: 'var(--space-6)',
              textAlign: 'center',
              backgroundColor: 'var(--bg-tertiary)',
              cursor: 'pointer',
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 'var(--space-3)',
              minHeight: '280px',
              transition: 'border-color var(--transition-fast)',
            }}
            onClick={() => document.getElementById('leaf-file-input').click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (e.dataTransfer.files[0]) {
                setSelectedFile(e.dataTransfer.files[0]);
                setPreview(URL.createObjectURL(e.dataTransfer.files[0]));
                setResult(null);
              }
            }}
          >
            {preview ? (
              <div style={{ position: 'relative', width: '100%', height: '100%', display: 'flex', justifyContent: 'center' }}>
                <img
                  src={preview}
                  alt={t('diseaseScan.selectedLeaf')}
                  style={{
                    maxHeight: '260px',
                    maxWidth: '100%',
                    borderRadius: 'var(--radius-lg)',
                    objectFit: 'contain',
                    boxShadow: 'var(--shadow-md)',
                  }}
                />
              </div>
            ) : (
              <>
                <div style={{
                  width: '64px',
                  height: '64px',
                  borderRadius: '50%',
                  backgroundColor: 'var(--bg-card)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  color: 'var(--primary-500)',
                  fontSize: '2rem',
                }}>
                  <FiUploadCloud />
                </div>
                <div>
                  <div style={{ fontWeight: 600, fontSize: 'var(--text-sm)' }}>
                    {t('diseaseScan.dropHere')}
                  </div>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', marginTop: '4px' }}>
                    {t('diseaseScan.formats')}
                  </div>
                </div>
              </>
            )}
            <input
              id="leaf-file-input"
              type="file"
              accept="image/*"
              style={{ display: 'none' }}
              onChange={handleFileChange}
            />
          </div>

          <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
            <button
              onClick={handleScan}
              className="btn btn-primary btn-lg"
              disabled={loading || !selectedFile}
              style={{ flex: 1 }}
            >
              {loading ? (
                <>
                  <span className="spinner" />
                  <span>{t('diseaseScan.analyzing')}</span>
                </>
              ) : (
                <>
                  <FiCamera />
                  <span>{t('diseaseScan.run')}</span>
                </>
              )}
            </button>

            {preview && (
              <button
                onClick={() => {
                  setSelectedFile(null);
                  setPreview(null);
                  setResult(null);
                }}
                className="btn btn-secondary btn-icon"
                title={t('diseaseScan.reset')}
              >
                <FiRefreshCw />
              </button>
            )}
          </div>
        </div>

        {/* Right: Diagnosis Report Card */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <RiPlantLine style={{ color: 'var(--primary-500)' }} />
              {t('diseaseScan.report')}
            </h2>
            {result && (
              <span className={`badge ${result.is_valid_leaf === false ? 'badge-danger' : result.is_healthy ? 'badge-success' : 'badge-danger'}`}>
                {result.is_valid_leaf === false ? t('diseaseScan.rejected') : result.is_healthy ? t('diseaseScan.healthy') : t('diseaseScan.infected')}
              </span>
            )}
          </div>

          {result ? (
            <div className="animate-fade-in" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
              {result.is_valid_leaf === false ? (
                /* Industrial Out-Of-Distribution Rejection Card */
                <div style={{
                  padding: 'var(--space-5)',
                  borderRadius: 'var(--radius-xl)',
                  backgroundColor: 'rgba(239, 68, 68, 0.08)',
                  border: '1px solid rgba(239, 68, 68, 0.3)',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 'var(--space-3)',
                }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
                    <div style={{
                      width: '40px',
                      height: '40px',
                      borderRadius: '50%',
                      backgroundColor: 'rgba(239, 68, 68, 0.15)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      color: 'var(--danger-500)',
                      fontSize: '1.25rem',
                      flexShrink: 0
                    }}>
                      <FiAlertTriangle />
                    </div>
                    <div>
                      <h3 style={{ fontSize: 'var(--text-lg)', fontWeight: 800, color: 'var(--text-primary)' }}>
                        {t('diseaseScan.noLeafTitle')}
                      </h3>
                      <p style={{ fontSize: 'var(--text-xs)', color: 'var(--danger-400)', fontWeight: 600 }}>
                        {t('diseaseScan.noLeafSub')}
                      </p>
                    </div>
                  </div>

                  <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                    {tx(result.description)}
                  </p>

                  <div style={{
                    padding: 'var(--space-3) var(--space-4)',
                    backgroundColor: 'var(--bg-card)',
                    borderRadius: 'var(--radius-lg)',
                    border: '1px solid var(--border-secondary)',
                    fontSize: 'var(--text-xs)',
                    color: 'var(--text-tertiary)',
                    lineHeight: 1.6
                  }}>
                    <strong style={{ color: 'var(--text-primary)' }}>{t('diseaseScan.photoTipsTitle')}</strong>
                    <ul style={{ paddingLeft: '1.2rem', marginTop: '4px', display: 'flex', flexDirection: 'column', gap: '2px' }}>
                      <li>{t('diseaseScan.tip1')}</li>
                      <li>{t('diseaseScan.tip2')}</li>
                      <li>{t('diseaseScan.tip3')}</li>
                    </ul>
                  </div>
                </div>
              ) : (
                <>
                  {/* Primary Diagnosis & Confidence Meter */}
                  <div style={{
                    padding: 'var(--space-4)',
                    borderRadius: 'var(--radius-xl)',
                    backgroundColor: result.is_healthy ? 'rgba(34, 197, 94, 0.08)' : 'rgba(239, 68, 68, 0.08)',
                    border: `1px solid ${result.is_healthy ? 'rgba(34, 197, 94, 0.3)' : 'rgba(239, 68, 68, 0.3)'}`,
                  }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <div>
                        <span style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-tertiary)' }}>
                          {tx(result.crop)}
                        </span>
                        <h3 style={{ fontSize: 'var(--text-xl)', fontWeight: 800, color: 'var(--text-primary)', marginTop: '2px' }}>
                          {tx(result.disease)}
                        </h3>
                        {result.scientific_name && (
                          <p style={{ fontSize: 'var(--text-xs)', fontStyle: 'italic', color: 'var(--text-secondary)' }}>
                            {t('diseaseScan.pathogen')} {result.scientific_name}
                          </p>
                        )}
                      </div>

                      <div style={{ textAlign: 'right' }}>
                        <div style={{ fontSize: 'var(--text-2xl)', fontWeight: 800, color: result.confidence >= 0.7 ? 'var(--primary-500)' : 'var(--danger-500)' }}>
                          {result.confidence_percentage}
                        </div>
                        <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('diseaseScan.confidence')}</div>
                      </div>
                    </div>

                    {/* Progress Bar */}
                    <div style={{
                      height: '8px',
                      borderRadius: 'var(--radius-full)',
                      backgroundColor: 'var(--bg-tertiary)',
                      overflow: 'hidden',
                      marginTop: 'var(--space-3)'
                    }}>
                      <div style={{
                        width: result.confidence_percentage,
                        height: '100%',
                        backgroundColor: result.confidence >= 0.85 ? 'var(--primary-500)' : result.confidence >= 0.70 ? 'var(--accent-500)' : 'var(--danger-500)',
                        transition: 'width 0.6s ease-out'
                      }} />
                    </div>
                  </div>

                  {/* Safety & Expert Review Escalation Banner */}
                  {result.needs_expert_review && (
                    <div style={{
                      display: 'flex',
                      gap: 'var(--space-3)',
                      padding: 'var(--space-3) var(--space-4)',
                      borderRadius: 'var(--radius-lg)',
                      backgroundColor: 'rgba(245, 158, 11, 0.1)',
                      border: '1px solid var(--accent-500)',
                      color: 'var(--accent-700)',
                      fontSize: 'var(--text-xs)',
                      lineHeight: 1.5,
                    }}>
                      <FiAlertTriangle style={{ fontSize: '1.25rem', flexShrink: 0 }} />
                      <div>
                        <strong>{t('diseaseScan.safetyTriggered')}</strong> {tx(result.escalation_message)}
                      </div>
                    </div>
                  )}

                  {/* Pathogen Description */}
                  <div>
                    <h4 style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-tertiary)', marginBottom: '4px' }}>
                      {t('diseaseScan.symptoms')}
                    </h4>
                    <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.6 }}>
                      {tx(result.description)}
                    </p>
                  </div>

                  {/* Differential Candidates (ViT 38-Class Probabilities) */}
                  {result.top_candidates && result.top_candidates.length > 1 && (
                    <div style={{
                      padding: 'var(--space-3) var(--space-4)',
                      borderRadius: 'var(--radius-lg)',
                      backgroundColor: 'var(--bg-tertiary)',
                      border: '1px solid var(--border-secondary)',
                      display: 'flex',
                      flexDirection: 'column',
                      gap: 'var(--space-2)'
                    }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                        <span style={{ fontSize: 'var(--text-xs)', fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-tertiary)' }}>
                          {t('diseaseScan.differential')}
                        </span>
                        <span style={{ fontSize: '10px', color: 'var(--primary-400)', fontWeight: 600 }}>
                          {t('diseaseScan.probabilities')}
                        </span>
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: '6px' }}>
                        {result.top_candidates.map((cand, idx) => (
                          <div key={idx} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', fontSize: 'var(--text-xs)' }}>
                            <span style={{ color: idx === 0 ? 'var(--text-primary)' : 'var(--text-secondary)', fontWeight: idx === 0 ? 600 : 400 }}>
                              {tx(cand.crop)} — {tx(cand.disease)}
                            </span>
                            <span style={{ fontFamily: 'monospace', fontWeight: 700, color: idx === 0 ? 'var(--primary-400)' : 'var(--text-tertiary)' }}>
                              {cand.confidence_percentage}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Agronomic Treatment & Dosage Protocol */}
                  <div style={{
                    padding: 'var(--space-4)',
                    borderRadius: 'var(--radius-lg)',
                    backgroundColor: 'var(--bg-tertiary)',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: 'var(--space-3)'
                  }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
                      <RiMedicineBottleLine style={{ color: 'var(--primary-500)', fontSize: '1.25rem' }} />
                      <h4 style={{ fontSize: 'var(--text-sm)', fontWeight: 700 }}>
                        {t('diseaseScan.treatmentTitle')}
                      </h4>
                    </div>

                    <div style={{ fontSize: 'var(--text-xs)', display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-2)' }}>
                      <div>
                        <span style={{ color: 'var(--text-tertiary)' }}>{t('diseaseScan.remedy')}</span>
                        <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{result.pesticide}</div>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-tertiary)' }}>{t('diseaseScan.dosage')}</span>
                        <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{result.dosage}</div>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-tertiary)' }}>{t('diseaseScan.phi')}</span>
                        <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{t('diseaseScan.days', { n: result.safety_interval_days })}</div>
                      </div>
                      <div>
                        <span style={{ color: 'var(--text-tertiary)' }}>{t('diseaseScan.method')}</span>
                        <div style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{t('diseaseScan.foliarSpray')}</div>
                      </div>
                    </div>

                    <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)', borderTop: '1px solid var(--border-secondary)', paddingTop: 'var(--space-2)' }}>
                      <strong>{t('diseaseScan.precautions')}</strong> {tx(result.precautions)}
                    </div>
                  </div>
                </>
              )}

              {/* Feedback Loop for Continuous Retraining */}
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid var(--border-primary)', paddingTop: 'var(--space-3)' }}>
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('diseaseScan.accurate')}</span>
                <div style={{ display: 'flex', gap: 'var(--space-2)' }}>
                  <button
                    onClick={() => handleFeedback(true)}
                    disabled={feedbackSent}
                    className="btn btn-secondary btn-sm"
                    style={{ color: 'var(--primary-500)' }}
                  >
                    <FiThumbsUp /> {t('diseaseScan.yesHelpful')}
                  </button>
                  <button
                    onClick={() => handleFeedback(false)}
                    disabled={feedbackSent}
                    className="btn btn-secondary btn-sm"
                    style={{ color: 'var(--danger-500)' }}
                  >
                    <FiThumbsDown /> {t('diseaseScan.no')}
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              minHeight: '280px',
              textAlign: 'center',
              color: 'var(--text-tertiary)',
              gap: 'var(--space-2)'
            }}>
              <FiCamera style={{ fontSize: '2.5rem', opacity: 0.5 }} />
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{t('diseaseScan.noScanTitle')}</div>
              <div style={{ fontSize: 'var(--text-xs)', maxWidth: '300px' }}>
                {t('diseaseScan.noScanHint')}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Diagnosis History */}
      {history.length > 0 && (
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
            <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <FiClock style={{ color: 'var(--primary-500)' }} />
              {t('diseaseScan.recent')}
            </h2>
            <button onClick={fetchHistory} className="btn btn-ghost btn-sm" title={t('diseaseScan.refresh')}>
              <FiRefreshCw />
            </button>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-3)' }}>
            {history.map((scan) => (
              <div
                key={scan.id}
                style={{
                  padding: 'var(--space-3)',
                  borderRadius: 'var(--radius-lg)',
                  border: '1px solid var(--border-primary)',
                  backgroundColor: 'var(--bg-tertiary)',
                  display: 'flex',
                  gap: 'var(--space-3)',
                  alignItems: 'center',
                }}
              >
                <AuthImage
                  src={scan.image_url}
                  alt={tx(scan.disease)}
                  style={{
                    width: '60px',
                    height: '60px',
                    borderRadius: 'var(--radius-md)',
                    objectFit: 'cover',
                    flexShrink: 0
                  }}
                />
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', textTransform: 'uppercase' }}>
                    {tx(scan.crop)}
                  </div>
                  <div style={{ fontWeight: 700, fontSize: 'var(--text-sm)', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                    {tx(scan.disease)}
                  </div>
                  <div style={{ display: 'flex', gap: 'var(--space-2)', fontSize: 'var(--text-xs)', marginTop: '2px' }}>
                    <span style={{ color: 'var(--primary-500)', fontWeight: 600 }}>{scan.confidence_percentage}</span>
                    <span style={{ color: 'var(--text-tertiary)' }}>•</span>
                    <span style={{ color: 'var(--text-secondary)' }}>{new Date(scan.created_at).toLocaleDateString(dateLocale)}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
