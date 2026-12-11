import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  FiHome, FiMessageSquare, FiCamera, 
  FiCompass, FiMapPin, FiTrendingUp, FiCloudRain, FiLayers 
} from 'react-icons/fi';
import { RiSeedlingLine, RiMedicineBottleLine, RiFlaskLine } from 'react-icons/ri';
import { useT } from '../i18n';

export const Sidebar = () => {
  const t = useT();
  const active = t('nav.badges.active');
  const live = t('nav.badges.live');
  const navItems = [
    { to: '/', label: t('nav.items.overview'), icon: <FiHome />, badge: null },
    { to: '/chat', label: t('nav.items.chat'), icon: <FiMessageSquare />, badge: active },
    { to: '/disease', label: t('nav.items.disease'), icon: <FiCamera />, badge: active },
    { to: '/crop-planner', label: t('nav.items.cropPlanner'), icon: <FiCompass />, badge: active },
    { to: '/treatment', label: t('nav.items.treatment'), icon: <RiMedicineBottleLine />, badge: active },
    { to: '/spray-planner', label: t('nav.items.sprayPlanner'), icon: <RiFlaskLine />, badge: t('nav.badges.new') },
    { to: '/growth-guide', label: t('nav.items.growthGuide'), icon: <RiSeedlingLine />, badge: active },
    { to: '/soil-advisory', label: t('nav.items.soil'), icon: <FiLayers />, badge: active },
    { to: '/weather', label: t('nav.items.weather'), icon: <FiCloudRain />, badge: live },
    { to: '/market', label: t('nav.items.market'), icon: <FiTrendingUp />, badge: live },
    { to: '/farm-setup', label: t('nav.items.farmSetup'), icon: <FiMapPin />, badge: null },
  ];

  return (
    <aside style={{
      width: 'var(--sidebar-width)',
      backgroundColor: 'var(--bg-sidebar)',
      borderRight: '1px solid var(--border-primary)',
      display: 'flex',
      flexDirection: 'column',
      padding: 'var(--space-4) var(--space-3)',
      overflowY: 'auto',
      flexShrink: 0,
    }}>
      <div style={{
        padding: '0 var(--space-3) var(--space-3)',
        fontSize: 'var(--text-xs)',
        fontWeight: 700,
        textTransform: 'uppercase',
        color: 'var(--text-tertiary)',
        letterSpacing: '0.05em'
      }}>
        {t('nav.sectionTitle')}
      </div>

      <nav style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-1)' }}>
        {navItems.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === '/'}
            style={({ isActive }) => ({
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              padding: 'var(--space-3) var(--space-3)',
              borderRadius: 'var(--radius-lg)',
              color: isActive ? 'var(--primary-500)' : 'var(--text-secondary)',
              backgroundColor: isActive ? 'var(--bg-card-hover)' : 'transparent',
              fontWeight: isActive ? 600 : 500,
              fontSize: 'var(--text-sm)',
              transition: 'all var(--transition-fast)',
              border: isActive ? '1px solid rgba(34, 197, 94, 0.2)' : '1px solid transparent',
            })}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
              <span style={{ fontSize: '1.15rem' }}>{item.icon}</span>
              <span>{item.label}</span>
            </div>
            {item.badge && (
              <span style={{
                fontSize: '0.65rem',
                padding: '2px 6px',
                borderRadius: 'var(--radius-sm)',
                backgroundColor: 'var(--bg-tertiary)',
                color: 'var(--text-tertiary)',
                fontWeight: 600,
              }}>
                {item.badge}
              </span>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Footer info in sidebar */}
      <div style={{
        marginTop: 'auto',
        padding: 'var(--space-4) var(--space-3) var(--space-2)',
        borderTop: '1px solid var(--border-primary)',
        fontSize: 'var(--text-xs)',
        color: 'var(--text-tertiary)'
      }}>
        <div style={{ fontWeight: 600, color: 'var(--text-secondary)', marginBottom: '4px' }}>
          {t('nav.footerTitle')}
        </div>
        <div>{t('nav.footerSub')}</div>
      </div>
    </aside>
  );
};
