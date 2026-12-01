import { Button, Card, ErrorBox, PageHeader } from '../components/ui'
import { useAction } from '../hooks/useAsync'
import { useEvent } from '../hooks/useEvent'
import { blob, download } from '../services/api'

export default function Reports() {
  const { event } = useEvent()
  const det = sessionStorage.getItem('rm_detection')
  const exp = useAction(async (format: 'geojson' | 'csv') => {
    const b = await blob('/api/reports/export', { method: 'POST', body: JSON.stringify({ event_id: event?.id, format, detection_id: det }) })
    download(b, format === 'csv' ? 'detections.csv' : 'rescuemind.geojson'); return true
  })
  return (
    <>
      <PageHeader title="Reports & Analytics" subtitle="Export the event's zones, facilities, georeferenced detections and plan status. Ungeoreferenced detections are counted but never given coordinates." />
      <Card title="Exports">
        <div className="flex flex-wrap gap-3"><Button disabled={!event || exp.busy} onClick={() => void exp.act('geojson')}>Download GeoJSON</Button><Button variant="ghost" disabled={!event || exp.busy} onClick={() => void exp.act('csv')}>Download detections CSV</Button></div>
        {!det && <p className="mt-3 text-sm text-mute">No drone analysis in this session, so the CSV will contain headers only.</p>}
        <div className="mt-3"><ErrorBox message={exp.error} /></div>
      </Card>
    </>
  )
}
