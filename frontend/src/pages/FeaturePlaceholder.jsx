import React from 'react';
import { Link } from 'react-router-dom';
import { FiArrowLeft, FiClock } from 'react-icons/fi';

export const FeaturePlaceholder = ({ title, stepNumber, description, features = [] }) => {
  return (
    <div className="page-content" style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-6)' }}>
      <div>
        <div style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
          <span className="badge badge-warning">
            <FiClock /> Scheduled for {stepNumber}
          </span>
        </div>
        <h1 style={{ fontFamily: 'var(--font-display)', fontSize: 'var(--text-2xl)', fontWeight: 800, marginTop: 'var(--space-1)' }}>
          {title}
        </h1>
        <p style={{ color: 'var(--text-secondary)', fontSize: 'var(--text-sm)', marginTop: '4px' }}>
          {description}
        </p>
      </div>

      <div className="card" style={{ maxWidth: '680px', display: 'flex', flexDirection: 'column', gap: 'var(--space-4)' }}>
        <h2 style={{ fontSize: 'var(--text-base)', fontWeight: 700 }}>
          Upcoming Capabilities in this Module
        </h2>

        <ul style={{ paddingLeft: 'var(--space-5)', display: 'flex', flexDirection: 'column', gap: 'var(--space-2)', color: 'var(--text-secondary)', fontSize: 'var(--text-sm)' }}>
          {features.map((f, i) => (
            <li key={i}>{f}</li>
          ))}
        </ul>

        <div style={{ paddingTop: 'var(--space-2)' }}>
          <Link to="/" className="btn btn-secondary btn-sm">
            <FiArrowLeft /> Return to Dashboard
          </Link>
        </div>
      </div>
    </div>
  );
};
