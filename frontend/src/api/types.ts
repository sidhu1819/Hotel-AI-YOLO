export type UserRole = 'admin' | 'staff'
export type TableStatus = 'OCCUPIED' | 'EMPTY' | 'DIRTY' | 'CLEAN'
export type TaskStatus = 'pending' | 'in_progress' | 'completed' | 'cancelled'

export interface User {
  id: number
  email: string
  full_name: string
  role: UserRole
  is_active: boolean
}

export interface RestaurantTable {
  id: number
  table_number: string
  name: string
  capacity: number
  section: string | null
  camera_id: number | null
  status: TableStatus
  people_count: number
  plate_count: number
  food_present: boolean
  occupied_since: string | null
  last_detection_at: string | null
  last_status_change: string
}

export interface CleaningTask {
  id: number
  table_id: number
  table_number: string | null
  assigned_to_id: number | null
  status: TaskStatus
  notes: string | null
  created_at: string
  started_at: string | null
  completed_at: string | null
}

export interface Camera {
  id: number
  name: string
  location: string | null
  source: string
  is_active: boolean
  created_at: string
}

export interface DashboardSummary {
  total_tables: number
  occupied: number
  empty: number
  dirty: number
  clean: number
  active_cameras: number
  pending_tasks: number
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: User
}
