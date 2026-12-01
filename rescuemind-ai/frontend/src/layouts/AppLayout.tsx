import { AnimatePresence, motion } from 'framer-motion'
import { Activity, BarChart3, Bell, Bot, ChevronsLeft, ChevronsRight, CloudRain, Globe2, LifeBuoy, LogOut, Map, Menu, Satellite, Settings, ShieldAlert, X } from 'lucide-react'
import { useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { useEvent } from '../hooks/useEvent'
import { useAuth } from '../services/auth'
import { useLang } from '../services/i18n'

export const NAV = [
  { to: '/', label: 'Overview', Icon: Activity },
  { to: '/prediction', label: 'Disaster Prediction', Icon: CloudRain },
  { to: '/warning', label: 'Early Warning Center', Icon: Bell },
  { to: '/satellite', label: 'Satellite Intelligence', Icon: Satellite },
  { to: '/drone', label: 'Drone Intelligence', Icon: Globe2 },
  { to: '/geo', label: 'Geospatial Analysis', Icon: Map },
  { to: '/agents', label: 'AI Agent Command Center', Icon: Bot },
  { to: '/rescue', label: 'Rescue Planning', Icon: ShieldAlert },
  { to: '/sos', label: 'SOS Management', Icon: LifeBuoy },
  { to: '/reports', label: 'Reports & Analytics', Icon: BarChart3 },
  { to: '/settings', label: 'Settings', Icon: Settings },
]

function NavList({ collapsed, onNav }: { collapsed: boolean; onNav?: () => void }) {
  return (
    <ul className="space-y-1">
      {NAV.map(({ to, label, Icon }) => (
        <li key={to}>
          <NavLink to={to} end={to === '/'} onClick={onNav} title={label}
            className={({ isActive }) => `flex min-h-[40px] items-center gap-3 rounded px-3 text-sm ${isActive ? 'bg-accent/15 text-ink ring-1 ring-accent' : 'text-mute hover:bg-card hover:text-ink'}`}>
            <Icon size={18} aria-hidden /><span className={collapsed ? 'sr-only' : ''}>{label}</span>
          </NavLink>
        </li>
      ))}
    </ul>
  )
}

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false)
  const [open, setOpen] = useState(false)
  const { session, logout } = useAuth()
  const { lang, setLang } = useLang()
  const { events, event, select } = useEvent()
  return (
    <div className="min-h-screen bg-bg">
      <a href="#main" className="skip-link">Skip to main content</a>
      <aside className={`fixed inset-y-0 left-0 hidden border-r border-line bg-panel p-3 md:block ${collapsed ? 'w-16' : 'w-64'}`}>
        <div className="mb-4 flex items-center justify-between px-2 py-2">
          {!collapsed && <span className="font-semibold">RescueMind AI</span>}
          <button onClick={() => setCollapsed(!collapsed)} aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'} className="rounded p-1 text-mute hover:bg-card">
            {collapsed ? <ChevronsRight size={18} /> : <ChevronsLeft size={18} />}
          </button>
        </div>
        <nav aria-label="Main"><NavList collapsed={collapsed} /></nav>
      </aside>
      <AnimatePresence>
        {open && (
          <motion.div initial={{ x: -280 }} animate={{ x: 0 }} exit={{ x: -280 }} transition={{ duration: 0.15 }} className="fixed inset-y-0 left-0 z-40 w-64 border-r border-line bg-panel p-3 md:hidden" role="dialog" aria-label="Navigation">
            <button onClick={() => setOpen(false)} aria-label="Close navigation" className="mb-3 rounded p-2 text-mute"><X size={18} /></button>
            <nav aria-label="Main mobile"><NavList collapsed={false} onNav={() => setOpen(false)} /></nav>
          </motion.div>
        )}
      </AnimatePresence>
      <div className={collapsed ? 'md:pl-16' : 'md:pl-64'}>
        <header className="sticky top-0 z-30 flex flex-wrap items-center gap-3 border-b border-line bg-bg/90 px-4 py-2 backdrop-blur">
          <button className="rounded p-2 md:hidden" onClick={() => setOpen(true)} aria-label="Open navigation"><Menu size={20} /></button>
          <label className="flex items-center gap-2 text-sm"><span className="sr-only">Active event</span>
            <select value={event?.id ?? ''} onChange={(e) => select(e.target.value)} className="min-h-[36px] max-w-[260px] rounded border border-line bg-panel px-2">
              {events.map((e) => <option key={e.id} value={e.id}>{e.name}</option>)}
            </select>
          </label>
          <div className="ml-auto flex items-center gap-3 text-sm">
            <label><span className="sr-only">Language</span>
              <select value={lang} onChange={(e) => setLang(e.target.value as 'en' | 'ta')} className="min-h-[36px] rounded border border-line bg-panel px-2"><option value="en">English</option><option value="ta">தமிழ்</option></select>
            </label>
            <span className="text-mute">{session?.role}</span>
            <button onClick={logout} className="flex items-center gap-1 rounded p-2 text-mute hover:bg-card" aria-label="Sign out"><LogOut size={16} /></button>
          </div>
        </header>
        <main id="main" tabIndex={-1} className="mx-auto max-w-7xl p-4 md:p-6"><Outlet /></main>
      </div>
    </div>
  )
}
