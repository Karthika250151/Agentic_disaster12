import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { useState } from 'react'
import { Button, Card, DataLabel, ErrorBox, Field, PageHeader, RiskBadge, Stat, Table } from '../components/ui'
import { useEvent } from '../hooks/useEvent'
import { useAction, useFetch } from '../hooks/useAsync'
import { get, post } from '../services/api'
import { can, useAuth } from '../services/auth'
import type { Prediction as P } from '../types'

const num = (v: string): number | undefined => (v.trim() === '' ? undefined : Number(v))

export default function Prediction() {
  const { session } = useAuth()
  const { event } = useEvent()
  const [f, setF] = useState({ rain: '140', fc: '210', elev: '8', hist: '6', loc: 'Chennai (demo)', label: 'simulated' })
  const hist = useFetch(() => get<P[]>('/api/prediction/history'))
  const run = useAction(async () => {
    const r = await post<P>('/api/prediction/analyze', { event_id: event?.id, location_name: f.loc, data_label: f.label,
      weather: { rainfall_mm_24h: num(f.rain), forecast_mm_72h: num(f.fc), elevation_m: num(f.elev), historical_flood_events: num(f.hist) } })
    hist.reload(); return r
  })
  const set = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value })
  const r = run.result
  return (
    <>
      <PageHeader title="Disaster Prediction" subtitle="Transparent weighted flood-risk index. Leave a field empty if the data is unavailable; the model renormalises and reports completeness." />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Inputs">
          <form className="grid grid-cols-2 gap-3" onSubmit={(e) => { e.preventDefault(); void run.act() }}>
            <Field label="Location" value={f.loc} onChange={set('loc')} maxLength={120} />
            <Field label="Data label" value={f.label} onChange={set('label')} hint="real, simulated, sample or operator_entered" />
            <Field label="Rainfall, last 24 h (mm)" type="number" min={0} step="any" value={f.rain} onChange={set('rain')} />
            <Field label="Forecast rainfall, 72 h (mm)" type="number" min={0} step="any" value={f.fc} onChange={set('fc')} />
            <Field label="Elevation (m)" type="number" step="any" value={f.elev} onChange={set('elev')} />
            <Field label="Flood events, last 10 years" type="number" min={0} step={1} value={f.hist} onChange={set('hist')} />
            <div className="col-span-2"><Button type="submit" disabled={run.busy || !can(session?.role, 'analyze')}>{run.busy ? 'Calculating…' : 'Calculate risk'}</Button>
              {!can(session?.role, 'analyze') && <span className="ml-3 text-xs text-mute">Your role is read-only.</span>}</div>
          </form>
          <div className="mt-3"><ErrorBox message={run.error} /></div>
        </Card>
        <Card title="Result">
          {!r ? <p className="text-sm text-mute">Submit the form to see the score and which factors drive it.</p> : (
            <div className="space-y-3">
              <div className="flex items-end gap-4"><Stat label="Risk score" value={`${r.score}/100`} /><RiskBadge level={r.level} /><DataLabel label={r.data_label} /></div>
              <p className="text-xs text-mute">Completeness {Math.round(r.completeness * 100)}%{r.missing.length ? ` · missing: ${r.missing.join(', ')}` : ''} · baseline model, validated: {String(r.validated)}</p>
              <div role="img" aria-label={`Factor contributions: ${Object.entries(r.factors).map(([k, v]) => `${k} ${v.points}`).join(', ')}`}>
                <ResponsiveContainer width="100%" height={180}><BarChart data={Object.entries(r.factors).map(([k, v]) => ({ factor: k, points: v.points }))}>
                  <CartesianGrid stroke="#26354B" /><XAxis dataKey="factor" stroke="#94A3B8" /><YAxis stroke="#94A3B8" /><Tooltip contentStyle={{ background: '#17243A', border: '1px solid #26354B' }} /><Bar dataKey="points" fill="#4F8CFF" />
                </BarChart></ResponsiveContainer>
              </div>
            </div>
          )}
        </Card>
      </div>
      <div className="mt-4"><Card title="History">
        {hist.data?.length ? <Table caption="Prediction history" head={['Time', 'Location', 'Score', 'Level', 'Label']} rows={hist.data.map((p) => [new Date(p.created_at).toLocaleString(), p.location_name, p.score, <RiskBadge key={p.id} level={p.level} />, p.data_label])} /> : <p className="text-sm text-mute">No predictions yet.</p>}
      </Card></div>
    </>
  )
}
