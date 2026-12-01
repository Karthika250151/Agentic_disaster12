import { useState } from 'react'
import { Button, Card, DataLabel, ErrorBox, Field, PageHeader, Stat } from '../components/ui'
import { useAction } from '../hooks/useAsync'
import { post } from '../services/api'
import { can, useAuth } from '../services/auth'

interface Sat { source: string; live: boolean; note: string; stats: { flooded_area_km2: number; method: string }; flood_extent_geojson: { geometry: { coordinates: number[][][] } } | null }

export default function Satellite() {
  const { session } = useAuth()
  const [f, setF] = useState({ bbox: '80.15,12.90,80.30,13.05', bs: '2025-10-01', be: '2025-10-20', as: '2025-11-25', ae: '2025-12-01' })
  const run = useAction(() => post<Sat>('/api/satellite/analyze', { bbox: f.bbox.split(',').map(Number), before_start: f.bs, before_end: f.be, after_start: f.as, after_end: f.ae }))
  const s = (k: keyof typeof f) => (e: React.ChangeEvent<HTMLInputElement>) => setF({ ...f, [k]: e.target.value })
  const r = run.result
  const ring = r?.flood_extent_geojson?.geometry.coordinates[0]
  return (
    <>
      <PageHeader title="Satellite Intelligence" subtitle="Sentinel-1 SAR before/after flood extent via Google Earth Engine. Without Earth Engine access the API returns a labelled sample, never fabricated live imagery." />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Analysis window">
          <form className="grid grid-cols-2 gap-3" onSubmit={(e) => { e.preventDefault(); void run.act() }}>
            <div className="col-span-2"><Field label="Bounding box (west,south,east,north)" value={f.bbox} onChange={s('bbox')} /></div>
            <Field label="Before: start" type="date" value={f.bs} onChange={s('bs')} /><Field label="Before: end" type="date" value={f.be} onChange={s('be')} />
            <Field label="After: start" type="date" value={f.as} onChange={s('as')} /><Field label="After: end" type="date" value={f.ae} onChange={s('ae')} />
            <div className="col-span-2"><Button type="submit" disabled={run.busy || !can(session?.role, 'analyze')}>{run.busy ? 'Analysing…' : 'Analyse flood extent'}</Button></div>
          </form>
          <div className="mt-3"><ErrorBox message={run.error} /></div>
        </Card>
        <Card title="Flood extent">
          {!r ? <p className="text-sm text-mute">Run an analysis to compare the before and after periods.</p> : (
            <div className="space-y-3">
              <div className="flex items-center gap-3"><DataLabel label={r.live ? 'real' : 'sample'} /><span className="text-sm">{r.source}</span></div>
              <p role="status" className="rounded border border-cyan p-2 text-sm text-cyan">{r.note}</p>
              <Stat label="Flooded area (km²)" value={r.stats.flooded_area_km2} /><p className="text-xs text-mute">Method: {r.stats.method}</p>
              {ring && <svg viewBox="0 0 200 120" className="w-full rounded border border-line bg-panel" role="img" aria-label="Outline of the flood extent polygon">
                <polygon fill="#4F8CFF55" stroke="#4F8CFF" points={ring.map(([lo, la]) => `${(lo - ring[0][0]) * 4000 + 20},${(ring[0][1] - la) * 4000 + 20}`).join(' ')} /></svg>}
            </div>
          )}
        </Card>
      </div>
    </>
  )
}
