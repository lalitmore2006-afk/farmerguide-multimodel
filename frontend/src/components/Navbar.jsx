import React, { useState, useEffect } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuthStore } from '../store/useAuthStore';
import { useFarmStore } from '../store/useFarmStore';
import { 
  FiSun, FiMoon, FiLogOut, FiUser, FiGlobe, 
  FiMapPin, FiPlusCircle, FiChevronDown 
} from 'react-icons/fi';
import { RiPlantLine } from 'react-icons/ri';

export const Navbar = () => {
  const navigate = useNavigate();
  const { user, logout } = useAuthStore();
  const { farms, activeFarm, setActiveFarm } = useFarmStore();
  
  const [theme, setTheme] = useState(
    localStorage.getItem('agrimind_theme') || 'dark'
  );
  const [showFarmDropdown, setShowFarmDropdown] = useState(false);

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('agrimind_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(prev => (prev === 'dark' ? 'light' : 'dark'));
  };

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <header style={{
      height: 'var(--header-height)',
      borderBottom: '1px solid var(--border-primary)',
      backgroundColor: 'var(--bg-secondary)',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '0 var(--space-6)',
      position: 'sticky',
      top: 0,
      zIndex: 40,
    }}>
      {/* Brand */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-4)' }}>
        <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <div style={{
            width: '38px',
            height: '38px',
            borderRadius: 'var(--radius-lg)',
            background: 'linear-gradient(135deg, var(--primary-500), var(--primary-700))',
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontSize: '1.3rem',
            boxShadow: 'var(--shadow-glow)'
          }}>
            <RiPlantLine />
          </div>
          <div>
            <span style={{
              fontFamily: 'var(--font-display)',
              fontSize: 'var(--text-xl)',
              fontWeight: 800,
              letterSpacing: '-0.02em',
              background: 'linear-gradient(135deg, var(--primary-500), var(--accent-400))',
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
            }}>
              AgriMind
            </span>
            <span style={{
              fontSize: 'var(--text-xs)',
              marginLeft: '4px',
              padding: '2px 6px',
              borderRadius: 'var(--radius-sm)',
              backgroundColor: 'var(--primary-100)',
              color: 'var(--primary-800)',
              fontWeight: 700,
              verticalAlign: 'middle',
            }}>
              AI
            </span>
          </div>
        </Link>

        {/* Farm Switcher */}
        {user && (
          <div style={{ position: 'relative', marginLeft: 'var(--space-4)' }}>
            <button
              onClick={() => setShowFarmDropdown(!showFarmDropdown)}
              className="btn btn-secondary btn-sm"
              style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}
            >
              <FiMapPin style={{ color: 'var(--primary-500)' }} />
              <span>{activeFarm ? activeFarm.name : 'No Farm Setup'}</span>
              <FiChevronDown />
            </button>

            {showFarmDropdown && (
              <div
                style={{
                  position: 'absolute',
                  top: '100%',
                  left: 0,
                  marginTop: 'var(--space-2)',
                  minWidth: '220px',
                  backgroundColor: 'var(--bg-card)',
                  border: '1px solid var(--border-primary)',
                  borderRadius: 'var(--radius-lg)',
                  boxShadow: 'var(--shadow-lg)',
                  padding: 'var(--space-2)',
                  zIndex: 50,
                }}
              >
                <div style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)', padding: 'var(--space-2)' }}>
                  YOUR FARMS
                </div>
                {farms.map((f) => (
                  <button
                    key={f.id}
                    onClick={() => {
                      setActiveFarm(f);
                      setShowFarmDropdown(false);
                    }}
                    style={{
                      width: '100%',
                      textAlign: 'left',
                      padding: 'var(--space-2) var(--space-3)',
                      borderRadius: 'var(--radius-md)',
                      backgroundColor: activeFarm?.id === f.id ? 'var(--bg-card-hover)' : 'transparent',
                      color: activeFarm?.id === f.id ? 'var(--primary-500)' : 'var(--text-primary)',
                      fontWeight: activeFarm?.id === f.id ? 600 : 400,
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      fontSize: 'var(--text-sm)'
                    }}
                  >
                    <span>{f.name}</span>
                    {f.area_acres && <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{f.area_acres} ac</span>}
                  </button>
                ))}
                <div style={{ borderTop: '1px solid var(--border-primary)', margin: 'var(--space-2) 0' }} />
                <button
                  onClick={() => {
                    setShowFarmDropdown(false);
                    navigate('/farm-setup');
                  }}
                  style={{
                    width: '100%',
                    textAlign: 'left',
                    padding: 'var(--space-2) var(--space-3)',
                    borderRadius: 'var(--radius-md)',
                    color: 'var(--primary-500)',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 'var(--space-2)',
                    fontSize: 'var(--text-sm)',
                    fontWeight: 600,
                  }}
                >
                  <FiPlusCircle /> Add New Farm
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Right Controls */}
      <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
        {/* Language Badge */}
        <div style={{
          display: 'flex',
          alignItems: 'center',
          gap: 'var(--space-1)',
          padding: '4px 10px',
          borderRadius: 'var(--radius-full)',
          backgroundColor: 'var(--bg-tertiary)',
          fontSize: 'var(--text-xs)',
          color: 'var(--text-secondary)'
        }}>
          <FiGlobe />
          <span>{user?.language_pref?.toUpperCase() || 'EN'}</span>
        </div>

        {/* Theme Toggle */}
        <button
          onClick={toggleTheme}
          className="btn-icon btn-ghost"
          aria-label="Toggle theme"
          title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
        >
          {theme === 'dark' ? <FiSun style={{ color: 'var(--accent-400)' }} /> : <FiMoon />}
        </button>

        {/* User Info & Logout */}
        {user ? (
          <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-3)' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <div style={{
                width: '34px',
                height: '34px',
                borderRadius: '50%',
                backgroundColor: 'var(--primary-600)',
                color: '#fff',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                fontWeight: 700,
                fontSize: 'var(--text-sm)'
              }}>
                {user.full_name?.charAt(0) || 'U'}
              </div>
              <div style={{ display: 'none', flexDirection: 'column' }}>
                <span style={{ fontSize: 'var(--text-sm)', fontWeight: 600 }}>{user.full_name}</span>
                <span style={{ fontSize: 'var(--text-xs)', color: 'var(--text-tertiary)' }}>{user.role}</span>
              </div>
            </div>

            <button
              onClick={handleLogout}
              className="btn btn-ghost btn-sm"
              title="Sign Out"
              style={{ color: 'var(--danger-500)' }}
            >
              <FiLogOut />
              <span>Logout</span>
            </button>
          </div>
        ) : (
          <Link to="/login" className="btn btn-primary btn-sm">
            Sign In
          </Link>
        )}
      </div>
    </header>
  );
};
