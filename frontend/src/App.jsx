import React from 'react';
import { Routes, Route, Navigate } from 'react-router-dom';
import { Toaster } from 'react-hot-toast';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Layout } from './components/Layout';
import { ProtectedRoute } from './components/ProtectedRoute';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { Dashboard } from './pages/Dashboard';
import { ChatPage } from './pages/ChatPage';
import { FarmSetup } from './pages/FarmSetup';
import { DiseaseDetection } from './pages/DiseaseDetection';
import { CropRecommendation } from './pages/CropRecommendation';
import { TreatmentAdvisor } from './pages/TreatmentAdvisor';
import { GrowthGuide } from './pages/GrowthGuide';
import { SoilAdvisory } from './pages/SoilAdvisory';
import { FeaturePlaceholder } from './pages/FeaturePlaceholder';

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
          <Route path="growth-guide" element={<GrowthGuide />} />
          <Route path="soil-advisory" element={<SoilAdvisory />} />
          <Route
            path="weather"
            element={
              <FeaturePlaceholder
                title="Hyperlocal Weather & Irrigation Intelligence"
                stepNumber="Step 6"
                description="Combines weather feeds with crop water consumption curves to advise daily irrigation."
                features={[
                  'Hyperlocal rainfall, temp, and humidity forecasts',
                  'Daily "Should I Irrigate Today?" intelligence check',
                  'Heavy rainfall, frost, and heatwave early warnings',
                  'Cross-checked with spray schedule to prevent rain wash-off',
                ]}
              />
            }
          />
          <Route
            path="market"
            element={
              <FeaturePlaceholder
                title="Mandi Price Tracking & Economic Decision Support"
                stepNumber="Step 7"
                description="Compares selling rates across nearby mandis with travel costs and price trend forecasts."
                features={[
                  'Live Agmarknet / eNAM commodity rate feeds',
                  'Distance and estimated freight transport cost subtraction',
                  'Net Return Ranking: Market Price − Transport Cost = True Net Profit',
                  'Short-term price trend forecasting (Sell Now vs Wait)',
                ]}
              />
            }
          />
        </Route>

        {/* Fallback */}
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ErrorBoundary>
  );
}
