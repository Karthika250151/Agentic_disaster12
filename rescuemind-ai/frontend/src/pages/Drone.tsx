import { useEffect, useState } from 'react'
import { Button, Card, ErrorBox, Field, PageHeader, Stat, Table } from '../components/ui'
import { useAction } from '../hooks/useAsync'
import { useEvent } from '../hooks/useEvent'
import { blob, download, post, upload } from '../services/api'
import { can, useAuth } from '../services/auth'
import type { DetectionResult } from '../types'

export const DETECTION_KEY = 'rm_detection'

export default function Drone() {
  const { session } = useAuth()
  const { event } = useEvent()
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [out, setOut] = useState<string | null>(null)
  const [cam, setCam] = useState({ lat: '', lon: '', alt: '', head: '', fov: '84' })
  const [conf, setConf] = useState('0.35')
  useEffect(() => { if (!file) return setPreview(null); const u = URL.createObjectURL(file); setPreview(u); return () => URL.revokeObjectURL(u) }, [file])

  const run = useAction(async () => {
    if (!file) throw new Error('Choose an image or video first')
    const up = await upload<{ media_id: string; kind: string }>('/api/detection/upload', file)
    const hasCam = cam.lat && cam.lon && cam.alt && cam.head
    const res = await post<DetectionResult>('/api/detection/analyze', {
      media_id: up.media_id, confidence: Number(conf), hfov_deg: Number(cam.fov),
      camera: hasCam ? { lat: Number(cam.lat), lon: Number(cam.lon), altitude_agl_m: Number(cam.alt), heading_deg: Number(cam.head), hfov_deg: Number(cam.fov) } : null,
    })
    sessionStorage.setItem(DETECTION_KEY, res.id)
    setOut(URL.createObjectURL(await blob(`/api/detection/results/${res.id}/annotated`)))
    return res
  })
  const r = run.result
  const exportCsv = async () => event && r && download(await blob('/api/reports/export', { method: 'POST', body: JSON.stringify({ event_id: event.id, format: 'csv', detection_id: r.id }) }), 'detections.csv')
  const c = (k: keyof typeof cam) => (e: React.ChangeEvent<HTMLInputElement>) => setCam({ ...cam, [k]: e.target.value })
  return (
    <>
      <PageHeader title="Drone Intelligence" subtitle="YOLO detection of people and vehicles. Detections get map coordinates only with a defensible nadir camera model; otherwise they are labelled ungeoreferenced." />
      <div className="grid gap-4 lg:grid-cols-2">
        <Card title="Media">
          <form className="space-y-3" onSubmit={(e) => { e.preventDefault(); void run.act() }}>
            <label className="block text-sm"><span className="mb-1 block text-mute">Drone image or video (JPG, PNG, MP4, MOV, AVI)</span>
              <input type="file" accept=".jpg,.jpeg,.png,.mp4,.mov,.avi" onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="block w-full text-sm" /></label>
            {preview && file && (file.type.startsWith('video') ? <video src={preview} controls className="w-full rounded" aria-label="Uploaded video preview" /> : <img src={preview} alt="Uploaded drone frame preview" className="max-h-64 rounded" />)}
            <fieldset className="grid grid-cols-2 gap-3 rounded border border-line p-3"><legend className="px-1 text-sm text-mute">Camera metadata (optional; EXIF/XMP is read when present)</legend>
              <Field label="Latitude" value={cam.lat} onChange={c('lat')} inputMode="decimal" /><Field label="Longitude" value={cam.lon} onChange={c('lon')} inputMode="decimal" />
              <Field label="Height above ground (m)" value={cam.alt} onChange={c('alt')} inputMode="decimal" /><Field label="Heading (° from north)" value={cam.head} onChange={c('head')} inputMode="decimal" />
              <Field label="Horizontal FOV (°)" value={cam.fov} onChange={c('fov')} inputMode="decimal" /><Field label="Min. confidence" value={conf} onChange={(e) => setConf(e.target.value)} inputMode="decimal" />
              <p className="col-span-2 text-xs text-mute">Assumes the camera points straight down over flat terrain.</p>
            </fieldset>
            <Button type="submit" disabled={run.busy || !file || !can(session?.role, 'analyze')}>{run.busy ? 'Detecting…' : 'Run detection'}</Button>
          </form>
          <div className="mt-3"><ErrorBox message={run.error} /></div>
        </Card>
        <Card title="Annotated output" actions={r && <Button variant="ghost" onClick={exportCsv}>Export CSV</Button>}>
          {!r ? <p className="text-sm text-mute">Results appear here after detection.</p> : (<div className="space-y-3">
            {out && (r.kind === 'video' ? <video src={out} controls className="w-full rounded" aria-label="Annotated video" /> : <img src={out} alt={`Annotated frame with ${r.summary.total} detections`} className="w-full rounded" />)}
            <div className="grid grid-cols-3 gap-3"><Stat label="Detections" value={r.summary.total} /><Stat label="Georeferenced" value={r.summary.georeferenced} /><Stat label="Processing (ms)" value={Math.round(r.processing_ms)} /></div>
            <p className="text-xs text-mute">Model {r.model} · frames processed {r.frames_processed} · camera source: {r.camera.source}. Buildings: {r.summary.unsupported_classes.building}</p>
          </div>)}
        </Card>
      </div>
      {r && <div className="mt-4"><Card title="Detections"><Table caption="Detections" head={['Class', 'Confidence', 'Frame', 'Time (s)', 'Box (x1,y1,x2,y2)', 'Location']}
        rows={r.detections.slice(0, 200).map((d) => [d.cls, d.confidence.toFixed(2), d.frame_index, d.timestamp_s, d.bbox_xyxy.map(Math.round).join(', '), d.lat !== null ? `${d.lat?.toFixed(6)}, ${d.lon?.toFixed(6)}` : `Ungeoreferenced (${d.georef_reason ?? 'n/a'})`])} /></Card></div>}
    </>
  )
}
