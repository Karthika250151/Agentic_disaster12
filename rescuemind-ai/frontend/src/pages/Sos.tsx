import { useState } from 'react'
import { Button, Card, ErrorBox, Field, PageHeader, Select, Table, TextArea } from '../components/ui'
import { useAction, useFetch } from '../hooks/useAsync'
import { get, patch, post } from '../services/api'
import { can, useAuth } from '../services/auth'
import { useLang } from '../services/i18n'
import type { SosReport } from '../types'

const STATUSES = ['Received', 'Under Review', 'Verified', 'Assigned', 'Resolved']

export default function Sos() {
  const { session } = useAuth()
  const { t } = useLang()
  const [f, setF] = useState({ category: 'trapped', severity: 'high', description: '', location_text: '', lat: '', lon: '', contact: '' })
  const [q, setQ] = useState('')
  const review = can(session?.role, 'sos_review')
  const rows = useFetch(() => (review ? get<SosReport[]>(`/api/sos${q ? `?q=${encodeURIComponent(q)}` : ''}`) : Promise.resolve([])), [review, q])
  const submit = useAction(async () => {
    const r = await post<{ id: string }>('/api/sos', { category: f.category, severity: f.severity, description: f.description, location_text: f.location_text, contact: f.contact,
      lat: f.lat ? Number(f.lat) : null, lon: f.lon ? Number(f.lon) : null })
    setF({ ...f, description: '' }); rows.reload(); return r
  })
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>) => setF({ ...f, [k]: e.target.value })
  return (
    <>
      <PageHeader title={t.sos} subtitle={t.sosHint} />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Submit a report">
          <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); void submit.act() }}>
            <div className="grid grid-cols-2 gap-3">
              <Select label="Category" value={f.category} onChange={set('category')}>{['medical', 'trapped', 'missing', 'shelter', 'supplies', 'other'].map((c) => <option key={c}>{c}</option>)}</Select>
              <Select label="Severity" value={f.severity} onChange={set('severity')}>{['low', 'medium', 'high', 'critical'].map((c) => <option key={c}>{c}</option>)}</Select>
            </div>
            <TextArea label="Description" value={f.description} onChange={set('description')} required minLength={5} maxLength={2000} />
            <Field label="Location (address or landmark)" value={f.location_text} onChange={set('location_text')} maxLength={200} />
            <div className="grid grid-cols-2 gap-3"><Field label="Latitude (optional)" value={f.lat} onChange={set('lat')} inputMode="decimal" /><Field label="Longitude (optional)" value={f.lon} onChange={set('lon')} inputMode="decimal" /></div>
            <Field label="Contact (optional, voluntary)" value={f.contact} onChange={set('contact')} maxLength={120} hint="Visible only to authorised operators." />
            <Button type="submit" disabled={submit.busy}>Send report</Button>
            {submit.result && <p role="status" className="text-sm text-risk-low">Report received. Reference {submit.result.id.slice(0, 8)}.</p>}
            <ErrorBox message={submit.error} />
          </form>
        </Card>
        <Card title="Reports (operators only)">
          {!review ? <p className="text-sm text-mute">Report details are restricted to OPERATOR and ADMIN roles to protect personal information.</p> : (<div className="space-y-3">
            <Field label="Search reports" value={q} onChange={(e) => setQ(e.target.value)} />
            <ErrorBox message={rows.error} />
            <Table caption="Emergency reports" head={['Time', 'Category', 'Severity', 'Description', 'Status']}
              rows={(rows.data ?? []).map((r) => [new Date(r.created_at).toLocaleString(), r.category, r.severity, r.description,
                <select key={r.id} aria-label={`Status for report ${r.id.slice(0, 8)}`} value={r.status} className="rounded border border-line bg-panel p-1" onChange={(e) => patch(`/api/sos/${r.id}`, { status: e.target.value }).then(rows.reload)}>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select>])} />
          </div>)}
        </Card>
      </div>
    </>
  )
}
