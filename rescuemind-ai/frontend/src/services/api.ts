import type { Role } from '../types'

const KEY = 'rm_token'
export const getToken = (): string | null => sessionStorage.getItem(KEY)
export const setToken = (t: string | null): void => (t ? sessionStorage.setItem(KEY, t) : sessionStorage.removeItem(KEY))
export const devToken = (role: Role, uid: string): string => `dev:${role}:${uid.replace(/[^a-zA-Z0-9]/g, '') || 'user'}`

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message) }
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  const headers = new Headers(init.headers)
  const token = getToken()
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (init.body && !(init.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  const res = await fetch(path, { ...init, headers })
  if (!res.ok) {
    let msg = res.statusText
    try {
      const j = await res.json()
      const d = j.detail ?? j.error?.message
      msg = typeof d === 'string' ? d : Array.isArray(d) ? d.map((e: { loc: string[]; msg: string }) => `${e.loc.slice(1).join('.')}: ${e.msg}`).join('; ') : msg
    } catch { /* non-JSON error body */ }
    throw new ApiError(res.status, msg)
  }
  return res
}

export const get = async <T,>(p: string): Promise<T> => (await request(p)).json()
export const post = async <T,>(p: string, body: unknown): Promise<T> => (await request(p, { method: 'POST', body: JSON.stringify(body) })).json()
export const patch = async <T,>(p: string, body: unknown): Promise<T> => (await request(p, { method: 'PATCH', body: JSON.stringify(body) })).json()
export const upload = async <T,>(p: string, f: File): Promise<T> => { const fd = new FormData(); fd.append('file', f); return (await request(p, { method: 'POST', body: fd })).json() }
export const blob = async (p: string, init?: RequestInit): Promise<Blob> => (await request(p, init)).blob()
export const download = (b: Blob, name: string): void => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = name; a.click(); URL.revokeObjectURL(a.href) }
