export type Role = 'VIEWER' | 'ANALYST' | 'OPERATOR' | 'ADMIN'
export type Level = 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL'

export interface Zone {
  id: string; name: string; lat: number; lon: number
  people_detected?: number; flood_extent_fraction?: number
  road_accessible?: boolean | null; damage_severity?: number | null; damage_source?: string
}
export interface Facility { id: string; name: string; kind: 'hospital' | 'shelter'; lat: number; lon: number; capacity?: number; verified: boolean; source: string }
export interface Weather { rainfall_mm_24h?: number; forecast_mm_72h?: number; elevation_m?: number; historical_flood_events?: number }
export interface EventDoc { id: string; name: string; data_label: string; weather: Weather; zones: Zone[]; facilities: Facility[]; resources: Record<string, number> }
export interface Prediction {
  id: string; created_at: string; location_name: string; data_label: string; score: number; level: Level; completeness: number
  factors: Record<string, { index: number; weight: number; points: number }>; missing: string[]; validated: boolean; input: Weather
}
export interface Detection {
  cls: string; confidence: number; bbox_xyxy: number[]; frame_index: number; timestamp_s: number
  lat: number | null; lon: number | null; georef_status: string; georef_reason: string | null
}
export interface DetectionResult {
  id: string; kind: 'image' | 'video'; frames_processed: number; processing_ms: number; model: string
  detections: Detection[]; summary: { counts: Record<string, number>; total: number; georeferenced: number; ungeoreferenced: number; unsupported_classes: Record<string, string> }
  camera: { source: string; note?: string }
}
export interface AgentStep { agent: string; status: string; duration_ms: number; summary: string; warnings: string[]; narrative_source: string; inputs: Record<string, unknown>; error: string | null }
export interface PlanItem {
  rank: number; zone_id: string; zone_name: string; priority_score: number; reasons: string[]
  needed: Record<string, number>; allocated: Record<string, number>; notes: string[]
  facility: { name: string; kind: string; verified: boolean; source: string } | null
  route: { distance_m: number; verified: boolean; status: string; mode: string } | null
}
export interface AgentRun { id: string; steps: AgentStep[]; plan: PlanItem[]; plan_id: string; total_ms: number; complete: boolean }
export interface Plan { id: string; event_id: string; status: string; plan: PlanItem[]; decided_at?: string; operator_notes?: string }
export interface Decision { id: string; plan_id: string; decision: string; operator: string; notes: string; created_at: string }
export interface SosReport { id: string; category: string; severity: string; description: string; location_text: string; status: string; created_at: string }
export interface Health { status: string; integrations: Record<string, string> }
