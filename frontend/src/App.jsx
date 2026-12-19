import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import { LanguageProvider } from './contexts/LanguageContext'
import { LoadingState } from './components/UIHelpers'
import AppLayout from './layouts/AppLayout'

import LoginPage from './pages/Auth/LoginPage'
import RegisterPage from './pages/Auth/RegisterPage'
import DashboardPage from './pages/Dashboard/DashboardPage'
import MarketIntelligencePage from './pages/MarketIntelligence/MarketIntelligencePage'
import PricePredictionPage from './pages/PricePrediction/PricePredictionPage'
import CropQualityPage from './pages/CropQuality/CropQualityPage'
import SpoilageRiskPage from './pages/SpoilageRisk/SpoilageRiskPage'
import LogisticsPage from './pages/Logistics/LogisticsPage'
import AssistantPage from './pages/Assistant/AssistantPage'
import MyFarmPage from './pages/Profile/MyFarmPage'
import AnalyticsPage from './pages/Analytics/AnalyticsPage'
import ProfilePage from './pages/Profile/ProfilePage'
import AdminPage from './pages/Admin/AdminPage'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
      staleTime: 30000,
    },
  },
})

function ProtectedRoute({ children }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-cream-100">
        <LoadingState message="Checking session..." />
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  return children
}

function AdminRoute({ children }) {
  const { user } = useAuth()
  if (user?.role !== 'admin') return <Navigate to="/dashboard" replace />
  return children
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <LanguageProvider>
        <AuthProvider>
          <BrowserRouter>
            <Routes>
              <Route path="/login" element={<LoginPage />} />
              <Route path="/register" element={<RegisterPage />} />

              <Route
                path="/"
                element={
                  <ProtectedRoute>
                    <AppLayout />
                  </ProtectedRoute>
                }
              >
                <Route index element={<Navigate to="/dashboard" replace />} />
                <Route path="dashboard" element={<DashboardPage />} />
                <Route path="markets" element={<MarketIntelligencePage />} />
                <Route path="predictions" element={<PricePredictionPage />} />
                <Route path="quality" element={<CropQualityPage />} />
                <Route path="spoilage" element={<SpoilageRiskPage />} />
                <Route path="logistics" element={<LogisticsPage />} />
                <Route path="assistant" element={<AssistantPage />} />
                <Route path="farm" element={<MyFarmPage />} />
                <Route path="analytics" element={<AnalyticsPage />} />
                <Route path="settings" element={<ProfilePage />} />
                <Route
                  path="admin"
                  element={
                    <AdminRoute>
                      <AdminPage />
                    </AdminRoute>
                  }
                />
              </Route>

              <Route path="*" element={<Navigate to="/dashboard" replace />} />
            </Routes>
          </BrowserRouter>
        </AuthProvider>
      </LanguageProvider>
    </QueryClientProvider>
  )
}
