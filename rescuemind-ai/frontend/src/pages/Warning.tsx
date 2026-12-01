import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Link } from 'react-router-dom'
import { Card, DataLabel, Empty, PageHeader, RiskBadge, Spinner } from '../components/ui'
import { useEvent } from '../hooks/useEvent'
import { MapView } from '../components/MapView'
import { useFetch } from '../hooks/useAsync'
import { get } from '../services/api'
import { useLang } from '../services/i18n'
import type { Prediction } from '../types'

const ACTIONS = ['Confirm alerts with the official meteorological and disaster authority.', 'Pre-position boats and pumps near low-lying zones.', 'Check and clear drainage and identify shelter capacity.', 'Notify residents in high-exposure zones through official channels.']

export default function Warning() {
  const { t } = useLang()
  const { event } = useEvent()
  const hist = useFetch(() => get<Prediction[]>('/api/prediction/history'))
  if (hist.loading) return <Spinner />
  const list = hist.data ?? []
  const latest = list[0]
  const chart = [...list].reverse().map((p) => ({ time: new Date(p.created_at).toLocaleTimeString(), observed: p.input.rainfall_mm_24h, forecast: p.input.forecast_mm_72h }))
  const alerting = latest && (latest.level === 'HIGH' || latest.level === 'CRITICAL')
  return (
    <>
      <PageHeader title="Early Warning Center" subtitle="Alerts raised from the latest risk predictions. Predictions are baseline estimates and must be confirmed by officials." />
      {!latest ? <Empty>No predictions yet. Run one in <Link className="text-cyan underline" to="/prediction">Disaster Prediction</Link>.</Empty> : (
        <div className="grid gap-4 lg:grid-cols-2">
          <div role={alerting ? 'alert' : 'status'} className="lg:col-span-2 rounded-lg border border-line bg-card p-4">
            <div className="flex flex-wrap items-center gap-3"><RiskBadge level={latest.level} /><DataLabel label={latest.data_label} /><span className="text-xs text-mute">Issued {new Date(latest.created_at).toLocaleString()} · {latest.location_name}</span></div>
            <p className="mt-2 text-lg">{t.alert(t.level[latest.level])}</p>
          </div>
          <Card title="Rainfall inputs over time (mm)">
            <div role="img" aria-label="Line chart of observed 24 hour and forecast 72 hour rainfall across predictions">
              <ResponsiveContainer width="100%" height={220}><LineChart data={chart}><CartesianGrid stroke="#26354B" /><XAxis dataKey="time" stroke="#94A3B8" /><YAxis stroke="#94A3B8" /><Tooltip contentStyle={{ background: '#17243A', border: '1px solid #26354B' }} /><Legend />
                <Line dataKey="observed" name="24 h observed" stroke="#35C6D8" /><Line dataKey="forecast" name="72 h forecast" stroke="#4F8CFF" strokeDasharray="5 3" /></LineChart></ResponsiveContainer>
            </div>
          </Card>
          <Card title="Why this level">
            <ul className="space-y-1 text-sm">{Object.entries(latest.factors).map(([k, v]) => <li key={k} className="flex justify-between"><span className="capitalize text-mute">{k}</span><span>{v.points} pts ({Math.round(v.weight * 100)}% weight)</span></li>)}</ul>
          </Card>
          <Card title="Affected zones"><MapView zones={event?.zones ?? []} facilities={event?.facilities ?? []} height={240} /></Card>
          <Card title="Recommended preventive actions (general guidance)"><ul className="list-disc space-y-1 pl-5 text-sm">{ACTIONS.map((a) => <li key={a}>{a}</li>)}</ul></Card>
        </div>
      )}
    </>
  )
}
