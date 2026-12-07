import { useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import type { CleaningTask, RestaurantTable, TaskStatus } from '../api/types'
import { LiveIndicator } from '../components/LiveIndicator'
import { StatCard } from '../components/StatCard'
import { TableCard } from '../components/TableCard'
import { useAuth } from '../auth/AuthContext'
import { useLiveTables } from '../hooks/useLiveTables'

export function StaffDashboard() {
  const { user } = useAuth()
  const { tables, connected, taskEventCount, mergeTable } = useLiveTables()
  const [tasks, setTasks] = useState<CleaningTask[]>([])
  const [busyId, setBusyId] = useState<number | null>(null)
  const [error, setError] = useState<string | null>(null)

  const loadTasks = useCallback(async () => {
    try {
      setTasks(await api.tasks(true))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not load tasks')
    }
  }, [])

  useEffect(() => {
    void loadTasks()
  }, [loadTasks, taskEventCount])

  async function handleClean(table: RestaurantTable) {
    setBusyId(table.id)
    setError(null)
    try {
      mergeTable(await api.cleanTable(table.id))
      await loadTasks()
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
      await loadTasks()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not request cleaning')
    } finally {
      setBusyId(null)
    }
  }

  async function updateTask(task: CleaningTask, status: TaskStatus) {
    setBusyId(-task.id)
    setError(null)
    try {
      await api.updateTask(task.id, status)
      await loadTasks()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not update task')
    } finally {
      setBusyId(null)
    }
  }

  const dirtyTables = tables.filter((table) => table.status === 'DIRTY').length

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-2xl font-semibold text-slate-100">My shift</h1>
            <LiveIndicator connected={connected} />
          </div>
          <p className="mt-1 text-sm text-slate-400">
            Cleaning tasks for {user?.full_name}. Complete a task to mark the table clean.
          </p>
        </div>
      </div>

      {error && (
        <p className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-3 py-2 text-sm text-rose-300">
          {error}
        </p>
      )}

      <div className="grid gap-3 sm:grid-cols-3">
        <StatCard label="Open tasks" value={tasks.length} hint="waiting for staff" />
        <StatCard label="Dirty tables" value={dirtyTables} accent="text-rose-300" />
        <StatCard label="Occupied" value={tables.filter((t) => t.status === 'OCCUPIED').length} accent="text-amber-300" />
      </div>

      <section className="rounded-xl border border-slate-800 bg-slate-900/40">
        <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-200">Cleaning queue</h2>
          <span className="text-xs text-slate-500">{tasks.length} open</span>
        </div>

        {tasks.length === 0 ? (
          <p className="px-4 py-8 text-center text-sm text-slate-500">
            Nothing to clean right now. Nice work.
          </p>
        ) : (
          <ul className="divide-y divide-slate-800">
            {tasks.map((task) => {
              const mine = task.assigned_to_id === user?.id
              const claimedByOther = task.assigned_to_id !== null && !mine
              return (
                <li key={task.id} className="flex flex-wrap items-center gap-3 px-4 py-3">
                  <div className="min-w-32">
                    <p className="text-sm font-semibold text-slate-200">
                      {task.table_number ?? `Table #${task.table_id}`}
                    </p>
                    <p className="text-xs text-slate-500">
                      {mine ? 'Assigned to you' : claimedByOther ? 'Assigned to another staff member' : 'Unassigned'}
                    </p>
                  </div>
                  <p className="flex-1 text-xs text-slate-400">{task.notes ?? 'Cleaning requested'}</p>
                  <span className="rounded-full border border-slate-700 px-2 py-0.5 text-[11px] uppercase tracking-wide text-slate-400">
                    {task.status.replace('_', ' ')}
                  </span>
                  <div className="flex gap-2">
                    {task.status === 'pending' && (
                      <button
                        type="button"
                        disabled={claimedByOther || busyId === -task.id}
                        onClick={() => updateTask(task, 'in_progress')}
                        className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-slate-500 hover:text-slate-100 disabled:opacity-40"
                      >
                        Start
                      </button>
                    )}
                    <button
                      type="button"
                      disabled={claimedByOther || busyId === -task.id}
                      onClick={() => updateTask(task, 'completed')}
                      className="rounded-lg bg-emerald-500 px-3 py-1.5 text-xs font-semibold text-slate-950 transition hover:bg-emerald-400 disabled:opacity-40"
                    >
                      {busyId === -task.id ? 'Saving…' : 'Mark clean'}
                    </button>
                  </div>
                </li>
              )
            })}
          </ul>
        )}
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-slate-200">Floor</h2>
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
      </section>
    </div>
  )
}
