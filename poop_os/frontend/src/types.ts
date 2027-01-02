export type EventItem = {
  editable?: boolean
  id: string
  latitude: number | null
  longitude: number | null
  accuracy_m: number | null
  occurred_at: string
  created_at: string
  updated_at: string
  source: "ios_shortcut" | "manual"
}

export type Stats = {
  last_poop: EventItem | null
  count_today: number
  count_total: number
  count_7d: number
  count_30d: number
  timezone: string
  server_time: string
  revision: string
}

export type SetupInfo = {
  api_token: string
  external_port: number
  host_port: number | null
  host_port_enabled: boolean
  timezone: string
  post_path: string
}

export type CreateBody = {
  id: string
  latitude: number | null
  longitude: number | null
  accuracy_m: number | null
  occurred_at: string
  source: "manual" | "ios_shortcut"
}
