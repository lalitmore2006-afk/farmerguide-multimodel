import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/useAuthStore';
import toast from 'react-hot-toast';
import { RiPlantLine } from 'react-icons/ri';
import { FiLock, FiMail, FiUser, FiPhone, FiArrowRight } from 'react-icons/fi';

export const Register = () => {
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    password: '',
    phone: '',
    role: 'farmer',
    language_pref: 'en',
  });
  const { register, loading, error, clearError } = useAuthStore();
  const navigate = useNavigate();

  const handleChange = (e) => {
    setFormData({ ...formData, [e.target.name]: e.target.value });
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    clearError();

    if (!formData.full_name || !formData.email || !formData.password) {
      toast.error('Please fill in all required fields.');
      return;
    }

    const res = await register(formData);
    if (res.success) {
      toast.success('Account created! Welcome to AgriMind AI.');
      navigate('/farm-setup'); // Guide new user to setup their farm
    } else {
      toast.error(res.message);
    }
  };

  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: 'var(--space-6)',
      background: 'radial-gradient(circle at 50% 20%, rgba(34, 197, 94, 0.08) 0%, transparent 60%), var(--bg-primary)',
    }}>
      <div className="card card-glass animate-scale-in" style={{
        width: '100%',
        maxWidth: '480px',
        padding: 'var(--space-8)',
      }}>
        {/* Header */}
        <div style={{ textAlign: 'center', marginBottom: 'var(--space-6)' }}>
          <div style={{
            width: '52px',
            height: '52px',
            borderRadius: 'var(--radius-xl)',
            background: 'linear-gradient(135deg, var(--primary-500), var(--primary-700))',
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            color: '#fff',
            fontSize: '1.8rem',
            marginBottom: 'var(--space-3)',
            boxShadow: 'var(--shadow-glow)',
          }}>
            <RiPlantLine />
          </div>
          <h1 style={{
            fontFamily: 'var(--font-display)',
            fontSize: 'var(--text-2xl)',
            fontWeight: 800,
            marginBottom: 'var(--space-1)',
          }}>
            Join AgriMind AI
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
            Empowering your agricultural decisions with precision AI
          </p>
        </div>

        {error && (
          <div style={{
            padding: 'var(--space-3)',
            backgroundColor: 'rgba(239, 68, 68, 0.1)',
            border: '1px solid var(--danger-500)',
            borderRadius: 'var(--radius-md)',
            color: 'var(--danger-500)',
            fontSize: 'var(--text-sm)',
            marginBottom: 'var(--space-4)',
          }}>
            {error}
          </div>
        )}

        {/* Form */}
        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
          <div className="input-group">
            <label className="input-label" htmlFor="full_name">Full Name *</label>
            <div style={{ position: 'relative' }}>
              <input
                id="full_name"
                name="full_name"
                type="text"
                className="input"
                placeholder="Ramesh Patil"
                value={formData.full_name}
                onChange={handleChange}
                required
                style={{ paddingLeft: 'var(--space-10)' }}
              />
              <FiUser style={{
                position: 'absolute',
                left: 'var(--space-4)',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-tertiary)',
              }} />
            </div>
          </div>

          <div className="input-group">
            <label className="input-label" htmlFor="email">Email Address *</label>
            <div style={{ position: 'relative' }}>
              <input
                id="email"
                name="email"
                type="email"
                className="input"
                placeholder="ramesh@example.com"
                value={formData.email}
                onChange={handleChange}
                required
                style={{ paddingLeft: 'var(--space-10)' }}
              />
              <FiMail style={{
                position: 'absolute',
                left: 'var(--space-4)',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-tertiary)',
              }} />
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 'var(--space-3)' }}>
            <div className="input-group">
              <label className="input-label" htmlFor="phone">Phone Number</label>
              <div style={{ position: 'relative' }}>
                <input
                  id="phone"
                  name="phone"
                  type="tel"
                  className="input"
                  placeholder="+91 98765 43210"
                  value={formData.phone}
                  onChange={handleChange}
                  style={{ paddingLeft: 'var(--space-10)' }}
                />
                <FiPhone style={{
                  position: 'absolute',
                  left: 'var(--space-4)',
                  top: '50%',
                  transform: 'translateY(-50%)',
                  color: 'var(--text-tertiary)',
                }} />
              </div>
            </div>

            <div className="input-group">
              <label className="input-label" htmlFor="language_pref">Preferred Language</label>
              <select
                id="language_pref"
                name="language_pref"
                className="input"
                value={formData.language_pref}
                onChange={handleChange}
              >
                <option value="en">English</option>
                <option value="hi">हिन्दी (Hindi)</option>
                <option value="mr">मराठी (Marathi)</option>
              </select>
            </div>
          </div>

          <div className="input-group">
            <label className="input-label" htmlFor="role">I am a</label>
            <select
              id="role"
              name="role"
              className="input"
              value={formData.role}
              onChange={handleChange}
            >
              <option value="farmer">Farmer (Individual / Cooperative)</option>
              <option value="shop_owner">Agricultural Shop Owner</option>
              <option value="admin">Agricultural Expert / Admin</option>
            </select>
          </div>

          <div className="input-group">
            <label className="input-label" htmlFor="password">Password *</label>
            <div style={{ position: 'relative' }}>
              <input
                id="password"
                name="password"
                type="password"
                className="input"
                placeholder="At least 6 characters"
                value={formData.password}
                onChange={handleChange}
                required
                minLength={6}
                style={{ paddingLeft: 'var(--space-10)' }}
              />
              <FiLock style={{
                position: 'absolute',
                left: 'var(--space-4)',
                top: '50%',
                transform: 'translateY(-50%)',
                color: 'var(--text-tertiary)',
              }} />
            </div>
          </div>

          <button
            type="submit"
            className="btn btn-primary btn-lg"
            disabled={loading}
            style={{ width: '100%', marginTop: 'var(--space-2)' }}
          >
            {loading ? (
              <span className="spinner" />
            ) : (
              <>
                <span>Create Account</span>
                <FiArrowRight />
              </>
            )}
          </button>
        </form>

        <div style={{
          marginTop: 'var(--space-6)',
          textAlign: 'center',
          fontSize: 'var(--text-sm)',
          color: 'var(--text-secondary)'
        }}>
          Already have an account?{' '}
          <Link to="/login" style={{ fontWeight: 600, color: 'var(--primary-500)' }}>
            Sign In
          </Link>
        </div>
      </div>
    </div>
  );
};
