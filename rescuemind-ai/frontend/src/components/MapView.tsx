import { useEffect, useRef } from 'react'
import type { Detection, Facility, Zone } from '../types'
import { Table } from './ui'

/* eslint-disable @typescript-eslint/no-explicit-any */
declare const google: any
const KEY = import.meta.env.VITE_GOOGLE_MAPS_API_KEY as string | undefined
let loader: Promise<void> | null = null
const loadMaps = (): Promise<void> =>
  (loader ??= new Promise((res, rej) => {
    const s = document.createElement('script')
    s.src = `https://maps.googleapis.com/maps/api/js?key=${KEY}&v=weekly`
    s.async = true; s.onload = () => res(); s.onerror = () => rej(new Error('Google Maps failed to load'))
    document.head.appendChild(s)
  }))

interface Props { zones: Zone[]; facilities: Facility[]; detections?: Detection[]; height?: number }

/** Google Map when a key is configured; otherwise a labelled SVG plot. A data table is always rendered as the accessible alternative. */
export function MapView({ zones, facilities, detections = [], height = 360 }: Props) {
  const ref = useRef<HTMLDivElement>(null)
  const pts = [...zones, ...facilities, ...detections.filter((d) => d.lat !== null).map((d) => ({ lat: d.lat as number, lon: d.lon as number }))]

  useEffect(() => {
    if (!KEY || !ref.current || pts.length === 0) return
    let cancelled = false
    loadMaps().then(() => {
      if (cancelled || !ref.current) return
      const map = new google.maps.Map(ref.current, { center: { lat: pts[0].lat, lng: pts[0].lon }, zoom: 11, mapTypeControl: false })
      const bounds = new google.maps.LatLngBounds()
      const add = (lat: number, lon: number, title: string, label: string) => { new google.maps.Marker({ map, position: { lat, lng: lon }, title, label }); bounds.extend({ lat, lng: lon }) }
      zones.forEach((z) => add(z.lat, z.lon, `Zone: ${z.name}`, 'Z'))
      facilities.forEach((f) => add(f.lat, f.lon, `${f.kind}: ${f.name}${f.verified ? '' : ' (unverified)'}`, f.kind === 'hospital' ? 'H' : 'S'))
      detections.forEach((d) => d.lat !== null && add(d.lat, d.lon as number, `${d.cls} ${d.confidence}`, 'D'))
      map.fitBounds(bounds)
    }).catch(() => { /* fallback plot below remains visible */ })
    return () => { cancelled = true }
  }, [zones, facilities, detections]) // eslint-disable-line react-hooks/exhaustive-deps

  const lats = pts.map((p) => p.lat), lons = pts.map((p) => p.lon)
  const [minLa, maxLa, minLo, maxLo] = [Math.min(...lats), Math.max(...lats), Math.min(...lons), Math.max(...lons)]
  const x = (lo: number) => 20 + ((lo - minLo) / (maxLo - minLo || 1)) * 560
  const y = (la: number) => 280 - ((la - minLa) / (maxLa - minLa || 1)) * 260

  return (
    <div>
      {KEY ? <div ref={ref} style={{ height }} className="rounded border border-line" role="application" aria-label="Interactive map" />
        : (
          <svg viewBox="0 0 600 300" style={{ height }} className="w-full rounded border border-line bg-panel" role="img" aria-label={`Schematic plot of ${zones.length} zones and ${facilities.length} facilities. Set VITE_GOOGLE_MAPS_API_KEY for the Google map.`}>
            {zones.map((z) => <g key={z.id}><circle cx={x(z.lon)} cy={y(z.lat)} r={9} fill="#EF4444" /><text x={x(z.lon) + 12} y={y(z.lat) + 4} fill="#F8FAFC" fontSize="11">{z.name}</text></g>)}
            {facilities.map((f) => <g key={f.id}><rect x={x(f.lon) - 7} y={y(f.lat) - 7} width={14} height={14} fill="#35C6D8" /><text x={x(f.lon) + 12} y={y(f.lat) + 4} fill="#94A3B8" fontSize="11">{f.kind === 'hospital' ? 'H' : 'S'}: {f.name}</text></g>)}
            {detections.filter((d) => d.lat !== null).map((d, i) => <circle key={i} cx={x(d.lon as number)} cy={y(d.lat as number)} r={3} fill="#4F8CFF" />)}
            <text x="10" y="294" fill="#94A3B8" fontSize="10">Schematic plot, not to scale · circle = zone, square = facility, dot = detection</text>
          </svg>
        )}
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-mute">Map data as a table</summary>
        <Table caption="Zones and facilities" head={['Type', 'Name', 'Latitude', 'Longitude', 'Status']}
          rows={[...zones.map((z) => ['Zone', z.name, z.lat, z.lon, z.road_accessible === false ? 'Road blocked' : z.road_accessible ? 'Road open' : 'Road unverified']),
            ...facilities.map((f) => [f.kind, f.name, f.lat, f.lon, f.verified ? 'Verified' : `Unverified (${f.source})`])]} />
      </details>
    </div>
  )
}
