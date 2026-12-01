import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { Spinner } from './components/ui'
import { EventProvider } from './hooks/useEvent'
import AppLayout from './layouts/AppLayout'
import Login from './pages/Login'
import { useAuth } from './services/auth'

const page = (loader: () => Promise<{ default: React.ComponentType }>) => lazy(loader)
const Overview = page(() => import('./pages/Overview'))
const Prediction = page(() => import('./pages/Prediction'))
const Warning = page(() => import('./pages/Warning'))
const Satellite = page(() => import('./pages/Satellite'))
const Drone = page(() => import('./pages/Drone'))
const Geo = page(() => import('./pages/Geo'))
const Agents = page(() => import('./pages/Agents'))
const Rescue = page(() => import('./pages/Rescue'))
const Sos = page(() => import('./pages/Sos'))
const Reports = page(() => import('./pages/Reports'))
const Settings = page(() => import('./pages/Settings'))

export default function App() {
  const { session } = useAuth()
  if (!session) return <Login />
  return (
    <EventProvider>
      <Suspense fallback={<Spinner />}>
        <Routes>
          <Route element={<AppLayout />}>
            <Route index element={<Overview />} />
            <Route path="prediction" element={<Prediction />} />
            <Route path="warning" element={<Warning />} />
            <Route path="satellite" element={<Satellite />} />
            <Route path="drone" element={<Drone />} />
            <Route path="geo" element={<Geo />} />
            <Route path="agents" element={<Agents />} />
            <Route path="rescue" element={<Rescue />} />
            <Route path="sos" element={<Sos />} />
            <Route path="reports" element={<Reports />} />
            <Route path="settings" element={<Settings />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </Suspense>
    </EventProvider>
  )
}
