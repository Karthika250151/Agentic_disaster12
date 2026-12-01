import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import type { EventDoc } from '../types'
import { get } from '../services/api'
import { useAuth } from '../services/auth'

const Ctx = createContext<{ events: EventDoc[]; event: EventDoc | null; select: (id: string) => void; error: string | null }>({ events: [], event: null, select: () => {}, error: null })

export function EventProvider({ children }: { children: ReactNode }) {
  const { session } = useAuth()
  const [events, setEvents] = useState<EventDoc[]>([])
  const [id, setId] = useState<string | null>(sessionStorage.getItem('rm_event'))
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { if (session) get<EventDoc[]>('/api/events').then(setEvents).catch((e: Error) => setError(e.message)) }, [session])
  const event = events.find((e) => e.id === id) ?? events[0] ?? null
  return <Ctx.Provider value={{ events, event, error, select: (v) => { sessionStorage.setItem('rm_event', v); setId(v) } }}>{children}</Ctx.Provider>
}
export const useEvent = () => useContext(Ctx)
