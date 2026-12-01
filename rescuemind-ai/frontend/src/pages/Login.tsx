import { useState } from 'react'
import { Button, ErrorBox, Field, Select } from '../components/ui'
import { useAuth } from '../services/auth'
import type { Role } from '../types'

const FIREBASE = import.meta.env.VITE_AUTH_MODE === 'firebase'

export default function Login() {
  const { loginDev, loginFirebase } = useAuth()
  const [role, setRole] = useState<Role>('OPERATOR')
  const [uid, setUid] = useState('demo')
  const [email, setEmail] = useState(''); const [pw, setPw] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const submit = async (e: React.FormEvent) => {
    e.preventDefault(); setErr(null)
    try { FIREBASE ? await loginFirebase(email, pw) : loginDev(role, uid) } catch (x) { setErr((x as Error).message) }
  }
  return (
    <main className="grid min-h-screen place-items-center p-4">
      <form onSubmit={submit} className="w-full max-w-sm space-y-4 rounded-lg border border-line bg-card p-6">
        <div><h1 className="text-2xl font-semibold">RescueMind AI</h1><p className="text-sm text-mute">Predict. Detect. Prioritize. Rescue.</p></div>
        {FIREBASE ? (<>
          <Field label="Email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="username" />
          <Field label="Password" type="password" value={pw} onChange={(e) => setPw(e.target.value)} required autoComplete="current-password" />
        </>) : (<>
          <p className="rounded border border-cyan p-2 text-xs text-cyan">Local development sign-in. The API only accepts these tokens when AUTH_MODE=dev.</p>
          <Field label="User name" value={uid} onChange={(e) => setUid(e.target.value)} required />
          <Select label="Role" value={role} onChange={(e) => setRole(e.target.value as Role)}>
            {(['VIEWER', 'ANALYST', 'OPERATOR', 'ADMIN'] as Role[]).map((r) => <option key={r}>{r}</option>)}
          </Select>
        </>)}
        <ErrorBox message={err} />
        <Button type="submit" className="w-full justify-center">Sign in</Button>
      </form>
    </main>
  )
}
