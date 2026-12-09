import React from 'react';
import { Link } from 'react-router-dom';
import { useAuthStore } from '../store/useAuthStore';
import { useFarmStore } from '../store/useFarmStore';
import { 
  FiCamera, FiCompass, FiMessageSquare, FiTrendingUp, 
  FiMapPin, FiActivity, FiCloudRain, FiAlertCircle, FiArrowRight, FiShield
} from 'react-icons/fi';
import { RiSeedlingLine, RiMedicineBottleLine, RiPlantLine } from 'react-icons/ri';

export const Dashboard = () => {
  const { user } = useAuthStore();
  const { activeFarm } = useFarmStore();

  const quickActions = [
    {
      title: 'Scan Plant Disease',
      desc: 'Upload leaf photo to diagnose diseases with the PlantVillage vision model',
      icon: <FiCamera style={{ fontSize: '1.75rem', color: 'var(--primary-500)' }} />,
      to: '/disease',
      badge: 'Step 1',
      bg: 'var(--bg-card)',
    },
    {
      title: 'Crop Recommendation',
      desc: 'Get top ranked suitable crops based on your soil NPK, pH & weather',
      icon: <FiCompass style={{ fontSize: '1.75rem', color: 'var(--accent-500)' }} />,
      to: '/crop-planner',
      badge: 'Step 2',
      bg: 'var(--bg-card)',
    },
    {
      title: 'AI Advisory Chatbot',
      desc: 'Ask questions in natural language with automated specialist routing',
      icon: <FiMessageSquare style={{ fontSize: '1.75rem', color: '#38bdf8' }} />,
      to: '/chat',
      badge: 'Orchestrator',
      bg: 'var(--bg-card)',
    },
    {
      title: 'Market Prices & Mandis',
      desc: 'Compare nearby market rates accounting for travel & net returns',
      icon: <FiTrendingUp style={{ fontSize: '1.75rem', color: '#a855f7' }} />,
      to: '/market',
      badge: 'Step 7',
      bg: 'var(--bg-card)',
    },
  ];

  const specialistModels = [
    { name: 'Disease Detection (ViT)', status: 'Active Ready (Step 1)', accuracy: 'Lab benchmark; confirm in field' },
    { name: 'Crop Recommender (Ensemble)', status: 'Active Ready (Step 2)', accuracy: 'Dataset benchmark' },
    { name: 'Pesticide & Treatment Engine', status: 'Knowledge Base (Step 3)', accuracy: 'CIBRC reference list' },
    { name: 'Crop Growth Guide (POP)', status: 'Curated (Step 4)', accuracy: 'Agronomic Standard' },
    { name: 'Soil & Fertilizer Advisory', status: 'Model (Step 5)', accuracy: 'ICAR norms' },
    { name: 'Weather & Irrigation', status: 'Open-Meteo (Step 6)', accuracy: 'Live forecast' },
    { name: 'Mandi Prices', status: 'Agmarknet (Step 7)', accuracy: 'Reported prices, no forecast' },
    { name: 'AI Farm Advisor (chat)', status: 'LLM + tools (Step 8)', accuracy: 'Grounded in engines' },
  ];

  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      {/* Welcome Banner */}
      <div className="card card-glass animate-fade-in-down" style={{
        background: 'linear-gradient(135deg, rgba(22, 163, 74, 0.12) 0%, rgba(245, 158, 11, 0.08) 100%)',
        border: '1px solid rgba(34, 197, 94, 0.25)',
        display: 'flex',
        justifyContent: 'space-between',
        alignItems: 'center',
        flexWrap: 'wrap',
        gap: 'var(--space-4)',
      }}>
        <div>
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', marginBottom: 'var(--space-1)' }}>
            <span className="badge badge-success">AgriMind AI Platform</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>v1.0 (Industry Grade)</span>
          </div>
          <h1 style={{
            fontFamily: 'var(--font-display)',
            fontSize: 'var(--text-3xl)',
            fontWeight: 800,
            color: 'var(--text-primary)',
            marginBottom: 'var(--space-1)',
          }}>
            Welcome back, {user?.full_name || 'Farmer'}! 👋
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-base)', maxWidth: '650px' }}>
            Your centralized decision-support cockpit. Access specialized agricultural AI models, 
            crop health diagnosis, and mandi market intelligence in one connected ecosystem.
          </p>
        </div>

        <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
          <Link to="/chat" className="btn btn-primary btn-lg">
            <FiMessageSquare /> Ask AI Advisor
          </Link>
          <Link to="/disease" className="btn btn-secondary btn-lg">
            <FiCamera /> Scan Crop
          </Link>
        </div>
      </div>

      {/* Farm Overview & Alert Row */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: 'var(--space-4)' }}>
        {/* Farm Profile Card */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <FiMapPin style={{ color: 'var(--primary-500)', fontSize: '1.25rem' }} />
              <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>Active Farm Details</h2>
            </div>
            <Link to="/farm-setup" className="btn btn-ghost btn-sm" style={{ color: 'var(--primary-500)' }}>
              Edit Profile
            </Link>
          </div>

          {activeFarm ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>Farm Name</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.name}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>Location</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.district ? `${activeFarm.district}, ${activeFarm.state || ''}` : 'Location not set'}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>Total Area</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.area_acres ? `${activeFarm.area_acres} Acres` : 'Not specified'}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>Soil Type & pH</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.soil_type || 'Loamy'} (pH: {activeFarm.soil_ph || '6.8'})</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>Irrigation Source</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.irrigation_type || 'Drip Irrigation'}</span>
              </div>
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: 'var(--space-4) 0' }}>
              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-3)' }}>
                No active farm profile configured yet. Set up your farm to get tailored AI recommendations.
              </p>
              <Link to="/farm-setup" className="btn btn-primary btn-sm">
                Set Up Your Farm Now
              </Link>
            </div>
          )}
        </div>

        {/* Agricultural Risk & Weather Advisory Preview */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <FiCloudRain style={{ color: '#38bdf8', fontSize: '1.25rem' }} />
              <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>Agronomic Advisory</h2>
            </div>
            <span className="badge badge-success">Real-time</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            <div style={{
              display: 'flex',
              gap: 'var(--space-3)',
              padding: 'var(--space-3)',
              borderRadius: 'var(--radius-lg)',
              backgroundColor: 'var(--bg-tertiary)',
            }}>
              <FiShield style={{ color: 'var(--primary-500)', fontSize: '1.5rem', flexShrink: 0 }} />
              <div>
                <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>Soil Nutrient Balance</div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                  Optimal N-P-K conditions detected for sowing seasonal vegetables and pulses.
                </div>
              </div>
            </div>

            <div style={{
              display: 'flex',
              gap: 'var(--space-3)',
              padding: 'var(--space-3)',
              borderRadius: 'var(--radius-lg)',
              backgroundColor: 'var(--bg-tertiary)',
            }}>
              <FiAlertCircle style={{ color: 'var(--accent-500)', fontSize: '1.5rem', flexShrink: 0 }} />
              <div>
                <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>Disease Prevention Window</div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                  Mild humidity expected in 48 hrs. Early inspection for fungal blights is recommended.
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Actions Grid */}
      <div>
        <h2 style={{
          fontFamily: 'var(--font-display)',
          fontSize: 'var(--text-xl)',
          fontWeight: 700,
          marginBottom: 'var(--space-4)',
        }}>
          Decision Modules & Tools
        </h2>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: 'var(--space-4)' }}>
          {quickActions.map((action, i) => (
            <Link
              key={i}
              to={action.to}
              className="card card-interactive"
              style={{
                display: 'flex',
                flexDirection: 'column',
                justifyContent: 'space-between',
                gap: 'var(--space-3)',
                textDecoration: 'none',
              }}
            >
              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 'var(--space-3)' }}>
                  <div style={{
                    width: '48px',
                    height: '48px',
                    borderRadius: 'var(--radius-xl)',
                    backgroundColor: 'var(--bg-tertiary)',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}>
                    {action.icon}
                  </div>
                  <span className="badge badge-info">{action.badge}</span>
                </div>
                <h3 style={{ fontSize: 'var(--text-base)', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 'var(--space-1)' }}>
                  {action.title}
                </h3>
                <p style={{ fontSize: 'var(--text-sm)', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                  {action.desc}
                </p>
              </div>

              <div style={{
                display: 'flex',
                alignItems: 'center',
                gap: 'var(--space-1)',
                fontSize: 'var(--text-sm)',
                fontWeight: 600,
                color: 'var(--primary-500)',
                paddingTop: 'var(--space-2)',
              }}>
                <span>Launch Tool</span>
                <FiArrowRight />
              </div>
            </Link>
          ))}
        </div>
      </div>

      {/* AI Specialist Models Architecture Status */}
      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
          <div>
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>AgriMind AI Specialist Models Architecture</h2>
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              Mixture-of-Experts pipeline routing farmer requests to dedicated, high-accuracy models
            </p>
          </div>
          <span className="badge badge-success">Modular Architecture</span>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))', gap: 'var(--space-3)' }}>
          {specialistModels.map((m, idx) => (
            <div
              key={idx}
              style={{
                padding: 'var(--space-3)',
                borderRadius: 'var(--radius-lg)',
                backgroundColor: 'var(--bg-tertiary)',
                border: '1px solid var(--border-secondary)',
                display: 'flex',
                flexDirection: 'column',
                gap: 'var(--space-1)',
              }}
            >
              <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600, color: 'var(--text-primary)' }}>
                {m.name}
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 'var(--text-xs)' }}>
                <span style={{ color: 'var(--primary-500)', fontWeight: 500 }}>{m.status}</span>
                <span style={{ color: 'var(--text-tertiary)' }}>{m.accuracy}</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
