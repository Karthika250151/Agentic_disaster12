import { Card, ErrorBox, PageHeader, Select, Spinner } from '../components/ui'
import { useFetch } from '../hooks/useAsync'
import { get } from '../services/api'
import { useAuth } from '../services/auth'
import { useLang } from '../services/i18n'
import type { Health } from '../types'

export default function Settings() {
  const { session } = useAuth()
  const { lang, setLang } = useLang()
  const h = useFetch(() => get<Health>('/health'))
  return (
    <>
      <PageHeader title="Settings" />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Preferences"><Select label="Language for emergency information" value={lang} onChange={(e) => setLang(e.target.value as 'en' | 'ta')}><option value="en">English</option><option value="ta">தமிழ் (Tamil)</option></Select></Card>
        <Card title="Account"><p className="text-sm">User: {session?.uid}</p><p className="text-sm">Role: {session?.role}</p><p className="mt-2 text-xs text-mute">Roles are enforced by the API on every request.</p></Card>
        <Card title="Integration status">{h.loading ? <Spinner /> : h.error ? <ErrorBox message={h.error} /> : <ul className="space-y-1 text-sm">{Object.entries(h.data!.integrations).map(([k, v]) => <li key={k} className="flex justify-between"><span className="text-mute">{k}</span><span>{v}</span></li>)}</ul>}</Card>
      </div>
    </>
  )
}
