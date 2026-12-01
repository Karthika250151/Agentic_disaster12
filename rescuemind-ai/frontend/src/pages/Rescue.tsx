import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Button, Card, Empty, ErrorBox, Field, PageHeader, Spinner, Table, TextArea } from '../components/ui'
import { useFetch, useAction } from '../hooks/useAsync'
import { get, post } from '../services/api'
import { can, useAuth } from '../services/auth'
import type { Decision, Plan } from '../types'
import { LAST_PLAN } from './Agents'

export default function Rescue() {
  const { session } = useAuth()
  const id = sessionStorage.getItem(LAST_PLAN)
  const plans = useFetch(() => get<Plan[]>('/api/rescue/plans'), [])
  const decisions = useFetch(() => get<Decision[]>('/api/rescue/decisions'))
  const [notes, setNotes] = useState('')
  const [edits, setEdits] = useState<Record<string, Record<string, number>>>({})
  const plan = plans.data?.find((p) => p.id === id) ?? plans.data?.[0]
  const decide = useAction(async (kind: 'approve' | 'reject') => {
    const r = await post<Plan>(`/api/rescue/${kind}`, { plan_id: plan?.id, notes, allocation_overrides: kind === 'approve' && Object.keys(edits).length ? edits : null })
    plans.reload(); decisions.reload(); return r
  })
  const pending = plan?.status === 'PENDING_APPROVAL'
  const editable = pending && can(session?.role, 'approve')
  const setAlloc = (zone: string, key: string, v: number) => setEdits({ ...edits, [zone]: { ...edits[zone], [key]: v } })
  if (plans.loading) return <Spinner />
  return (
    <>
      <PageHeader title="Rescue Planning" subtitle="Ranked zones with proposed resources. Routes are straight-line estimates until verified road data is available. Nothing is dispatched; approval records the operator's decision." />
      <ErrorBox message={plans.error} />
      {!plan ? <Empty>No plan yet. Run the <Link className="text-cyan underline" to="/agents">agent analysis</Link> first.</Empty> : (<div className="space-y-4">
        <Card title={`Plan status: ${plan.status}`}>
          <Table caption="Ranked zones and proposed allocation" head={['Rank', 'Zone', 'Priority', 'Why', 'Teams', 'Boats', 'Vehicles', 'Facility and route']}
            rows={plan.plan.map((p) => [p.rank, p.zone_name, p.priority_score, <ul key="r" className="list-disc pl-4 text-xs">{p.reasons.map((x) => <li key={x}>{x}</li>)}</ul>,
              ...(['teams', 'boats', 'vehicles'] as const).map((k) => editable
                ? <Field key={k} label={`${p.zone_name} ${k}`} type="number" min={0} defaultValue={p.allocated[k]} className="w-20" onChange={(e) => setAlloc(p.zone_id, k, Math.max(0, Number(e.target.value)))} />
                : `${p.allocated[k]}/${p.needed[k]}`),
              <div key="f" className="text-xs">{p.facility ? `${p.facility.name}${p.facility.verified ? '' : ' (unverified)'}` : 'None available'}{p.route && <div className="text-mute">~{(p.route.distance_m / 1000).toFixed(1)} km straight line · {p.route.status}</div>}{p.notes.map((n) => <div key={n} className="text-risk-moderate">{n}</div>)}</div>])} />
        </Card>
        {pending && (<Card title="Operator decision">
          {!can(session?.role, 'approve') ? <p className="text-sm text-mute">Only OPERATOR or ADMIN roles can approve or reject plans.</p> : (<div className="space-y-3">
            <TextArea label="Operator notes" value={notes} onChange={(e) => setNotes(e.target.value)} maxLength={2000} />
            <div className="flex gap-3"><Button disabled={decide.busy} onClick={() => void decide.act('approve')}>Approve plan</Button><Button variant="danger" disabled={decide.busy} onClick={() => void decide.act('reject')}>Reject plan</Button></div>
            <ErrorBox message={decide.error} /></div>)}
        </Card>)}
        <Card title="Decision history">{decisions.data?.length ? <Table caption="Decision history" head={['Time', 'Decision', 'Operator', 'Notes']} rows={decisions.data.map((d) => [new Date(d.created_at).toLocaleString(), d.decision, d.operator, d.notes || '—'])} /> : <p className="text-sm text-mute">No decisions yet.</p>}</Card>
      </div>)}
    </>
  )
}
