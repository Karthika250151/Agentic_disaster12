import { createContext, useContext, useState, type ReactNode } from 'react'
import type { Role } from '../types'
import { devToken, setToken } from './api'

interface Session { role: Role; uid: string }
const Ctx = createContext<{ session: Session | null; loginDev: (r: Role, uid: string) => void; loginFirebase: (e: string, p: string) => Promise<void>; logout: () => void }>({
  session: null, loginDev: () => {}, loginFirebase: async () => {}, logout: () => {},
})
const load = (): Session | null => { try { return JSON.parse(sessionStorage.getItem('rm_session') ?? 'null') } catch { return null } }

export function AuthProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(load)
  const save = (s: Session | null) => { sessionStorage.setItem('rm_session', JSON.stringify(s)); setSession(s) }
  const loginDev = (role: Role, uid: string) => { setToken(devToken(role, uid)); save({ role, uid }) }
  const loginFirebase = async (email: string, pw: string) => {
    const { initializeApp } = await import('firebase/app')
    const { getAuth, signInWithEmailAndPassword } = await import('firebase/auth')
    const app = initializeApp({ apiKey: import.meta.env.VITE_FIREBASE_API_KEY, authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN, projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID })
    const cred = await signInWithEmailAndPassword(getAuth(app), email, pw)
    const tok = await cred.user.getIdTokenResult()
    setToken(tok.token)
    const role = (tok.claims.role as Role) ?? 'VIEWER' // role comes from a server-set custom claim; the API re-checks it
    save({ role, uid: cred.user.uid })
  }
  const logout = () => { setToken(null); save(null) }
  return <Ctx.Provider value={{ session, loginDev, loginFirebase, logout }}>{children}</Ctx.Provider>
}
export const useAuth = () => useContext(Ctx)
export const can = (role: Role | undefined, perm: 'analyze' | 'approve' | 'sos_review'): boolean => {
  const p: Record<Role, string[]> = { VIEWER: [], ANALYST: ['analyze'], OPERATOR: ['analyze', 'approve', 'sos_review'], ADMIN: ['analyze', 'approve', 'sos_review'] }
  return !!role && p[role].includes(perm)
}
