import { CheckCircle2, Clock, Loader2, XCircle } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button, Card, ErrorBox, PageHeader, Stat } from '../components/ui'
import { useAction } from '../hooks/useAsync'
import { useEvent } from '../hooks/useEvent'
import { post } from '../services/api'
import { can, useAuth } from '../services/auth'
import type { AgentRun } from '../types'

export const LAST_PLAN = 'rm_plan'
const ORDER = ['Prediction Agent', 'Vision Agent', 'Damage Assessment Agent', 'Geospatial Agent', 'Priority Agent', 'Rescue Planning Agent']

export default function Agents() {
  const { session } = useAuth()
  const { event } = useEvent()
  const run = useAction(async () => {
    const r = await post<AgentRun>('/api/agents/analyze', { event_id: event?.id, detection_id: sessionStorage.getItem('rm_detection') })
    sessionStorage.setItem(LAST_PLAN, r.plan_id); return r
  })
  const r = run.result
  const icon = (s: string) => (s === 'done' ? <CheckCircle2 className="text-risk-low" size={16} aria-label="done" /> : s === 'failed' ? <XCircle className="text-risk-critical" size={16} aria-label="failed" /> : s === 'running' ? <Loader2 className="animate-spin" size={16} aria-label="running" /> : <Clock size={16} aria-label="pending" />)
  return (
    <>
      <PageHeader title="AI Agent Command Center" subtitle="Prediction and Vision run in parallel; Damage, Geospatial, Priority and Rescue Planning then run in sequence. Calculations are deterministic; Gemini (when configured) only explains them." />
      <div className="mb-4 flex items-center gap-3">
        <Button onClick={() => void run.act()} disabled={run.busy || !event || !can(session?.role, 'analyze')}>{run.busy ? 'Agents running…' : 'Run agent analysis'}</Button>
        {r && <Link to="/rescue" className="text-sm text-cyan underline">Review the plan for approval</Link>}
      </div>
      <ErrorBox message={run.error} />
      {run.busy && <p role="status" className="text-sm text-mute">Executing workflow…</p>}
      {r && (<div className="grid gap-4 lg:grid-cols-3">
        <Card title="Run"><div className="grid grid-cols-2 gap-3"><Stat label="Total (ms)" value={Math.round(r.total_ms)} /><Stat label="Complete" value={r.complete ? 'Yes' : 'No'} /></div>
          <p className="mt-3 text-xs text-mute">Narration: {r.steps[0]?.narrative_source}. Human approval is required before any dispatch.</p></Card>
        <div className="space-y-3 lg:col-span-2">
          <ol aria-label="Decision timeline" className="space-y-3">
            {[...r.steps].sort((a, b) => ORDER.indexOf(a.agent) - ORDER.indexOf(b.agent)).map((s) => (
              <li key={s.agent}><Card><div className="flex items-center justify-between"><h3 className="flex items-center gap-2 font-medium">{icon(s.status)}{s.agent}</h3><span className="text-xs text-mute">{s.duration_ms} ms · {s.narrative_source}</span></div>
                {s.error ? <ErrorBox message={s.error} /> : <p className="mt-2 break-words text-sm">{s.summary}</p>}
                {s.warnings.length > 0 && <ul className="mt-2 list-disc pl-5 text-xs text-risk-moderate">{s.warnings.map((w) => <li key={w}>{w}</li>)}</ul>}
              </Card></li>))}
          </ol>
        </div>
      </div>)}
    </>
  )
}
