import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider } from './hooks/useAuth'
import ProtectedRoute  from './components/ProtectedRoute'
import Layout          from './components/Layout'
import LandingPage     from './pages/LandingPage'
import LoginPage       from './pages/LoginPage'
import SignupPage      from './pages/SignupPage'
import DashboardPage   from './pages/DashboardPage'
import InsightsPage    from './pages/InsightsPage'
import AnomaliesPage   from './pages/AnomaliesPage'
import ReportsPage     from './pages/ReportsPage'
import UploadPage      from './pages/UploadPage'
import ExplorerPage    from './pages/ExplorerPage'

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        {/* Public */}
        <Route path="/"       element={<LandingPage />} />
        <Route path="/login"  element={<LoginPage />} />
        <Route path="/signup" element={<SignupPage />} />

        {/* Protected — all app pages require login */}
        <Route element={<ProtectedRoute />}>
          <Route element={<Layout />}>
            <Route path="/dashboard"  element={<DashboardPage />} />
            <Route path="/insights"   element={<InsightsPage />} />
            <Route path="/anomalies"  element={<AnomaliesPage />} />
            <Route path="/explorer"   element={<ExplorerPage />} />
            <Route path="/reports"    element={<ReportsPage />} />
            <Route path="/upload"     element={<UploadPage />} />
          </Route>
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AuthProvider>
  )
}
