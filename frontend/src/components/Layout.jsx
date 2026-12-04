import React, { Suspense, useEffect } from 'react';
import { Outlet } from 'react-router-dom';
import { Navbar } from './Navbar';
import { Sidebar } from './Sidebar';
import { useFarmStore } from '../store/useFarmStore';

export const Layout = () => {
  const { fetchFarms } = useFarmStore();

  useEffect(() => {
    fetchFarms();
  }, [fetchFarms]);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', overflow: 'hidden' }}>
      <Navbar />
      <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
        <Sidebar />
        <main style={{
          flex: 1,
          overflowY: 'auto',
          backgroundColor: 'var(--bg-primary)',
          padding: 'var(--space-6)',
        }}>
          <div style={{ maxWidth: 'var(--max-content-width)', margin: '0 auto' }}>
            <Suspense fallback={<p role="status" style={{ color: 'var(--text-secondary)' }}>Loading…</p>}>
              <Outlet />
            </Suspense>
          </div>
        </main>
      </div>
    </div>
  );
};
