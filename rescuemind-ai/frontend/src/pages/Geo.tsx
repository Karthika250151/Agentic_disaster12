import { Card, DataLabel, Empty, ErrorBox, PageHeader, Spinner, Table } from '../components/ui'
import { MapView } from '../components/MapView'
import { useEvent } from '../hooks/useEvent'
import { useFetch } from '../hooks/useAsync'
import { get } from '../services/api'
import type { Detection, Facility, Zone } from '../types'

interface Layers { data_label: string; zones: Zone[]; facilities: Facility[]; detections: Detection[]; ungeoreferenced_detections: number }

export default function Geo() {
  const { event } = useEvent()
  const det = sessionStorage.getItem('rm_detection')
  const layers = useFetch(() => (event ? get<Layers>(`/api/map/layers?event_id=${event.id}${det ? `&detection_id=${det}` : ''}`) : Promise.resolve(null)), [event?.id])
  if (!event || layers.loading) return <Spinner />
  const l = layers.data
  return (
    <>
      <PageHeader title="Geospatial Analysis" subtitle="Zones, facilities and georeferenced detections for the active event." />
      <ErrorBox message={layers.error} />
      {l && (<div className="space-y-4">
        <Card title="Map" actions={<DataLabel label={l.data_label} />}><MapView zones={l.zones} facilities={l.facilities} detections={l.detections} height={420} /></Card>
        <Card title="Detection locations">
          {!det ? <Empty>No drone analysis yet. Run one in Drone Intelligence to place detections here.</Empty> : (<>
            <p className="mb-2 text-sm text-mute">{l.detections.length} georeferenced · {l.ungeoreferenced_detections} ungeoreferenced (kept off the map because no defensible camera model was available).</p>
            <Table caption="Georeferenced detections" head={['Class', 'Confidence', 'Latitude', 'Longitude']} rows={l.detections.slice(0, 100).map((d) => [d.cls, d.confidence.toFixed(2), d.lat?.toFixed(6) ?? '', d.lon?.toFixed(6) ?? ''])} /></>)}
        </Card>
      </div>)}
    </>
  )
}
