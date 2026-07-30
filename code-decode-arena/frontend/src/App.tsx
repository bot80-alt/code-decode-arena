import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth/AuthContext'
import { Protected } from './components/Protected'
import LoginPage from './pages/LoginPage'
import RegisterPage from './pages/RegisterPage'
import DashboardPage from './pages/DashboardPage'
import InstructionsPage from './pages/InstructionsPage'
import RoundsPage from './pages/RoundsPage'
import ChallengePage from './pages/ChallengePage'
import LeaderboardPage from './pages/LeaderboardPage'
import AdminPage from './pages/AdminPage'

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/dashboard"
            element={
              <Protected>
                <DashboardPage />
              </Protected>
            }
          />
          <Route
            path="/instructions"
            element={
              <Protected>
                <InstructionsPage />
              </Protected>
            }
          />
          <Route
            path="/rounds"
            element={
              <Protected>
                <RoundsPage />
              </Protected>
            }
          />
          <Route
            path="/questions/:id"
            element={
              <Protected>
                <ChallengePage />
              </Protected>
            }
          />
          <Route
            path="/leaderboard"
            element={
              <Protected>
                <LeaderboardPage />
              </Protected>
            }
          />
          <Route
            path="/admin"
            element={
              <Protected admin>
                <AdminPage />
              </Protected>
            }
          />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
