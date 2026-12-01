import { Link } from 'react-router-dom'
import { Card, DataLabel, ErrorBox, PageHeader, Spinner, Stat, Table } from '../components/ui'
import { useEvent } from '../hooks/useEvent'
import { useFetch } from '../hooks/useAsync'
import { get } from '../services/api'
import type { Decision, Health, Prediction } from '../types'

export default function Overview() {
  const { event, error } = useEvent()
  const health = useFetch(() => get<Health>('/health'))
  const preds = useFetch(() => get<Prediction[]>('/api/prediction/history'))
  const decisions = useFetch(() => get<Decision[]>('/api/rescue/decisions'))
  const latest = preds.data?.[0]
  return (
    <>
      <PageHeader title="Overview" subtitle="Flood prediction, drone evidence and rescue planning for the active event." />
      <ErrorBox message={error} />
      {!event ? <Spinner label="Loading events" /> : (
        <div className="grid gap-4 lg:grid-cols-3">
          <Card title="Active event">
            <p className="font-medium">{event.name}</p>
            <p className="mt-1"><DataLabel label={event.data_label} /></p>
            <div className="mt-4 grid grid-cols-3 gap-3"><Stat label="Zones" value={event.zones.length} /><Stat label="Facilities" value={event.facilities.length} /><Stat label="Boats" value={event.resources.boats ?? 0} /></div>
          </Card>
          <Card title="Latest risk prediction">
            {latest ? <><Stat label={`${latest.location_name} · ${latest.level}`} value={`${latest.score}/100`} /><p className="mt-2 text-xs text-mute">Baseline model, not validated against ground truth.</p></> : <p className="text-sm text-mute">No predictions yet. <Link className="text-cyan underline" to="/prediction">Run a prediction</Link>.</p>}
          </Card>
          <Card title="Data source status">
            {health.loading ? <Spinner /> : health.error ? <ErrorBox message={health.error} /> : (
              <ul className="space-y-1 text-sm">{Object.entries(health.data!.integrations).map(([k, v]) => <li key={k} className="flex justify-between gap-2"><span className="text-mute">{k}</span><span>{v}</span></li>)}</ul>
            )}
          </Card>
          <div className="lg:col-span-3">
            <Card title="Recent operator decisions">
              {decisions.data?.length ? <Table caption="Decisions" head={['Time', 'Decision', 'Operator', 'Notes']} rows={decisions.data.map((d) => [new Date(d.created_at).toLocaleString(), d.decision, d.operator, d.notes || '—'])} />
                : <p className="text-sm text-mute">No decisions recorded. Run the agents, then review the plan in <Link className="text-cyan underline" to="/rescue">Rescue Planning</Link>.</p>}
            </Card>
          </div>
        </div>
      )}
    </>
  )
}
