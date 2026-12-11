import React, { lazy } from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Layout } from './components/Layout';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Login } from './pages/Login';
import { Register } from './pages/Register';

// Feature pages load on first visit, so the login screen doesn't download the chat's markdown
// renderer or the other pages. Layout wraps the <Outlet> in <Suspense>.
// Pages use named exports; React.lazy needs a module whose default export is the component.
const lazyPage = (loader, name) => lazy(() => loader().then((m) => ({ default: m[name] })));
const Dashboard = lazyPage(() => import('./pages/Dashboard.jsx'), 'Dashboard');
const ChatPage = lazyPage(() => import('./pages/ChatPage.jsx'), 'ChatPage');
const FarmSetup = lazyPage(() => import('./pages/FarmSetup.jsx'), 'FarmSetup');
const DiseaseDetection = lazyPage(() => import('./pages/DiseaseDetection.jsx'), 'DiseaseDetection');
const CropRecommendation = lazyPage(() => import('./pages/CropRecommendation.jsx'), 'CropRecommendation');
const TreatmentAdvisor = lazyPage(() => import('./pages/TreatmentAdvisor.jsx'), 'TreatmentAdvisor');
const SprayPlanner = lazyPage(() => import('./pages/SprayPlanner.jsx'), 'SprayPlanner');
const GrowthGuide = lazyPage(() => import('./pages/GrowthGuide.jsx'), 'GrowthGuide');
const SoilAdvisory = lazyPage(() => import('./pages/SoilAdvisory.jsx'), 'SoilAdvisory');
const WeatherPage = lazyPage(() => import('./pages/WeatherPage.jsx'), 'WeatherPage');
const MarketPrices = lazyPage(() => import('./pages/MarketPrices.jsx'), 'MarketPrices');

export default function App() {
  return (
    // Wraps the Toaster too, so a toast that fails to render shows the fallback, not a blank page.
    <ErrorBoundary>
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 3500,
          style: {
            background: 'var(--bg-card)',
            color: 'var(--text-primary)',
            border: '1px solid var(--border-primary)',
            borderRadius: 'var(--radius-lg)',
            boxShadow: 'var(--shadow-lg)',
            fontSize: 'var(--text-sm)',
          },
        }}
      />

      <Routes>
        {/* Public Routes */}
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />

        {/* Protected App Routes */}
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <Layout />
            </ProtectedRoute>
          }
        >
          <Route index element={<Dashboard />} />
          <Route path="chat" element={<ChatPage />} />
          <Route path="disease" element={<DiseaseDetection />} />
          <Route path="crop-planner" element={<CropRecommendation />} />
          <Route path="farm-setup" element={<FarmSetup />} />
          <Route path="treatment" element={<TreatmentAdvisor />} />
          <Route path="spray-planner" element={<SprayPlanner />} />
          <Route path="growth-guide" element={<GrowthGuide />} />
          <Route path="soil-advisory" element={<SoilAdvisory />} />
          <Route path="weather" element={<WeatherPage />} />
          <Route path="market" element={<MarketPrices />} />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ErrorBoundary>
  );
}
