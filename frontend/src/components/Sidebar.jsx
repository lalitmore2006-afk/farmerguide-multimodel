import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  FiHome, FiMessageSquare, FiCamera, 
  FiCompass, FiMapPin, FiTrendingUp, FiCloudRain, FiLayers 
} from 'react-icons/fi';
import { RiSeedlingLine, RiMedicineBottleLine, RiFlaskLine } from 'react-icons/ri';

export const Sidebar = () => {
  const navItems = [
    { to: '/', label: 'Overview', icon: <FiHome />, badge: null },
    { to: '/chat', label: 'AI Farm Advisor', icon: <FiMessageSquare />, badge: 'Active' },
    { to: '/disease', label: 'Disease Scanner', icon: <FiCamera />, badge: 'Active' },
    { to: '/crop-planner', label: 'Crop Recommendation', icon: <FiCompass />, badge: 'Active' },
    { to: '/treatment', label: 'Pesticide & Treatment', icon: <RiMedicineBottleLine />, badge: 'Active' },
    { to: '/spray-planner', label: 'Spray Planner & Mix Check', icon: <RiFlaskLine />, badge: 'New' },
    { to: '/growth-guide', label: 'Crop Growth Guide', icon: <RiSeedlingLine />, badge: 'Active' },
    { to: '/soil-advisory', label: 'Soil Health & Fertilizer', icon: <FiLayers />, badge: 'Active' },
    { to: '/weather', label: 'Weather & Irrigation', icon: <FiCloudRain />, badge: 'Live' },
    { to: '/market', label: 'Market Prices', icon: <FiTrendingUp />, badge: 'Live' },
    { to: '/farm-setup', label: 'Farm Profiles', icon: <FiMapPin />, badge: null },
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
        Agricultural Intelligence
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
          AgriMind Mixture-of-Experts
        </div>
        <div>Active Model Router v1.0</div>
      </div>
    </aside>
  );
};
