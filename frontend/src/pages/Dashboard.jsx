import React from 'react';
import { Link } from 'react-router-dom';
import { useAuthStore } from '../store/useAuthStore';
import { useFarmStore } from '../store/useFarmStore';
import { 
  FiCamera, FiCompass, FiMessageSquare, FiTrendingUp, 
  FiMapPin, FiActivity, FiCloudRain, FiAlertCircle, FiArrowRight, FiShield
} from 'react-icons/fi';
import { RiSeedlingLine, RiMedicineBottleLine, RiPlantLine } from 'react-icons/ri';
import { Tx, useT } from '../i18n';

export const Dashboard = () => {
  const t = useT();
  const { user } = useAuthStore();
  const { activeFarm } = useFarmStore();

  const quickActions = [
    {
      title: t('dashboard.actions.scanTitle'),
      desc: t('dashboard.actions.scanDesc'),
      icon: <FiCamera style={{ fontSize: '1.75rem', color: 'var(--primary-500)' }} />,
      to: '/disease',
      badge: t('dashboard.step', { n: 1 }),
      bg: 'var(--bg-card)',
    },
    {
      title: t('dashboard.actions.cropTitle'),
      desc: t('dashboard.actions.cropDesc'),
      icon: <FiCompass style={{ fontSize: '1.75rem', color: 'var(--accent-500)' }} />,
      to: '/crop-planner',
      badge: t('dashboard.step', { n: 2 }),
      bg: 'var(--bg-card)',
    },
    {
      title: t('dashboard.actions.chatTitle'),
      desc: t('dashboard.actions.chatDesc'),
      icon: <FiMessageSquare style={{ fontSize: '1.75rem', color: '#38bdf8' }} />,
      to: '/chat',
      badge: t('dashboard.actions.chatBadge'),
      bg: 'var(--bg-card)',
    },
    {
      title: t('dashboard.actions.marketTitle'),
      desc: t('dashboard.actions.marketDesc'),
      icon: <FiTrendingUp style={{ fontSize: '1.75rem', color: '#a855f7' }} />,
      to: '/market',
      badge: t('dashboard.step', { n: 7 }),
      bg: 'var(--bg-card)',
    },
  ];

  const specialistModels = ['disease', 'crop', 'pesticide', 'growth', 'soil', 'weather', 'mandi', 'chat'].map((key) => ({
    name: t(`dashboard.models.${key}.name`),
    status: t(`dashboard.models.${key}.status`),
    accuracy: t(`dashboard.models.${key}.accuracy`),
  }));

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
            <span className="badge badge-success">{t('dashboard.platformBadge')}</span>
            <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{t('dashboard.version')}</span>
          </div>
          <h1 style={{
            fontFamily: 'var(--font-display)',
            fontSize: 'var(--text-3xl)',
            fontWeight: 800,
            color: 'var(--text-primary)',
            marginBottom: 'var(--space-1)',
          }}>
            {t('dashboard.welcome', { name: user?.full_name || t('dashboard.farmerFallback') })}
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-base)', maxWidth: '650px' }}>
            {t('dashboard.intro')}
          </p>
        </div>

        <div style={{ display: 'flex', gap: 'var(--space-3)' }}>
          <Link to="/chat" className="btn btn-primary btn-lg">
            <FiMessageSquare /> {t('dashboard.askAdvisor')}
          </Link>
          <Link to="/disease" className="btn btn-secondary btn-lg">
            <FiCamera /> {t('dashboard.scanCrop')}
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
              <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{t('dashboard.farmDetails')}</h2>
            </div>
            <Link to="/farm-setup" className="btn btn-ghost btn-sm" style={{ color: 'var(--primary-500)' }}>
              {t('dashboard.editProfile')}
            </Link>
          </div>

          {activeFarm ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>{t('dashboard.farmName')}</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.name}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>{t('dashboard.location')}</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.district ? `${activeFarm.district}, ${activeFarm.state || ''}` : t('dashboard.locationNotSet')}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>{t('dashboard.totalArea')}</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.area_acres ? t('dashboard.acres', { n: activeFarm.area_acres }) : t('dashboard.notSpecified')}</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid var(--border-secondary)', paddingBottom: 'var(--space-2)' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>{t('dashboard.soilTypePh')}</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.soil_type ? <Tx>{activeFarm.soil_type}</Tx> : t('dashboard.notSpecified')} (pH: {activeFarm.soil_ph ?? t('dashboard.notSpecified')})</span>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>{t('dashboard.irrigationSource')}</span>
                <span style={{ fontWeight: 600 }}>{activeFarm.irrigation_type ? <Tx>{activeFarm.irrigation_type}</Tx> : t('dashboard.notSpecified')}</span>
              </div>
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: 'var(--space-4) 0' }}>
              <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginBottom: 'var(--space-3)' }}>
                {t('dashboard.noFarm')}
              </p>
              <Link to="/farm-setup" className="btn btn-primary btn-sm">
                {t('dashboard.setupFarm')}
              </Link>
            </div>
          )}
        </div>

        {/* Agricultural Risk & Weather Advisory Preview */}
        <div className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 'var(--space-4)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <FiCloudRain style={{ color: '#38bdf8', fontSize: '1.25rem' }} />
              <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{t('dashboard.advisoryTitle')}</h2>
            </div>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-3)' }}>
            <Link to="/soil-advisory" style={{
              display: 'flex',
              gap: 'var(--space-3)',
              padding: 'var(--space-3)',
              borderRadius: 'var(--radius-lg)',
              backgroundColor: 'var(--bg-tertiary)',
              textDecoration: 'none',
              color: 'inherit',
            }}>
              <FiShield style={{ color: 'var(--primary-500)', fontSize: '1.5rem', flexShrink: 0 }} />
              <div>
                <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{t('dashboard.soilBalanceTitle')}</div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                  {t('dashboard.soilBalanceBody')}
                </div>
              </div>
            </Link>

            <Link to="/weather" style={{
              display: 'flex',
              gap: 'var(--space-3)',
              padding: 'var(--space-3)',
              borderRadius: 'var(--radius-lg)',
              backgroundColor: 'var(--bg-tertiary)',
              textDecoration: 'none',
              color: 'inherit',
            }}>
              <FiAlertCircle style={{ color: 'var(--accent-500)', fontSize: '1.5rem', flexShrink: 0 }} />
              <div>
                <div style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{t('dashboard.diseaseWindowTitle')}</div>
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
                  {t('dashboard.diseaseWindowBody')}
                </div>
              </div>
            </Link>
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
          {t('dashboard.modulesTitle')}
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
                <span>{t('dashboard.launchTool')}</span>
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
            <h2 style={{ fontSize: 'var(--text-lg)', fontWeight: 700 }}>{t('dashboard.modelsTitle')}</h2>
            <p style={{ fontSize: 'var(--text-xs)', color: 'var(--text-secondary)' }}>
              {t('dashboard.modelsSubtitle')}
            </p>
          </div>
          <span className="badge badge-success">{t('dashboard.modularBadge')}</span>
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
