import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import type { Camera, RestaurantTable, TableStatus } from '../api/types'
import { LiveIndicator } from '../components/LiveIndicator'
import { StatCard } from '../components/StatCard'
import { TableCard } from '../components/TableCard'
import { useLiveTables } from '../hooks/useLiveTables'

export function AdminDashboard() {
  const { tables, connected, mergeTable } = useLiveTables()
  const [cameras, setCameras] = useState<Camera[]>([])
  const [busyId, setBusyId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    api.cameras().then(setCameras).catch(() => setCameras([]))
  }, [])

  const counts = useMemo(() => {
    const byStatus: Record<TableStatus, number> = { OCCUPIED: 0, DIRTY: 0, CLEAN: 0, EMPTY: 0 }
    for (const table of tables) byStatus[table.status] += 1
    return byStatus
  }, [tables])

  async function handleClean(table: RestaurantTable) {
    setBusyId(table.id)
    setError(null)
    try {
      mergeTable(await api.cleanTable(table.id))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update table')
    } finally {
      setBusyId(null)
    }
  }

  async function handleRequestCleaning(table: RestaurantTable) {
    setBusyId(table.id)
    setError(null)
    try {
      await api.requestCleaning(table.id)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not request cleaning')
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-slate-100">Floor overview</h1>
            <LiveIndicator connected={connected} />
          </div>
          <p className="mt-1 text-sm text-slate-400">
            Live table states from {cameras.filter((camera) => camera.is_active).length} active
            camera(s).
          </p>
        </div>
        <Link
          to="/cameras"
          className="rounded-lg border border-slate-700 px-3 py-1.5 text-sm text-slate-300 transition hover:border-slate-500 hover:text-slate-100"
        >
          Manage cameras
        </Link>
      </div>

      {error && (
        <p className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-300">
          {error}
        </p>
      )}

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Occupied" value={counts.OCCUPIED} accent="text-amber-300" hint="guests seated" />
        <StatCard label="Needs cleaning" value={counts.DIRTY} accent="text-rose-300" hint="dirty tables" />
        <StatCard label="Ready" value={counts.CLEAN} accent="text-emerald-300" hint="verified clean" />
        <StatCard
          label="Tables"
          value={tables.length}
          hint={`${counts.EMPTY} empty · ${cameras.length} cameras`}
        />
      </div>

      {tables.length === 0 ? (
        <div className="rounded-xl border border-dashed border-slate-800 p-10 text-center text-sm text-slate-500">
          No tables yet. The backend seeds demo tables on first start.
        </div>
      ) : (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {tables.map((table) => (
            <TableCard
              key={table.id}
              table={table}
              busy={busyId === table.id}
              onClean={handleClean}
              onRequestCleaning={handleRequestCleaning}
            />
          ))}
        </div>
      )}
    </div>
  )
}
