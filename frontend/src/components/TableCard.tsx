import type { RestaurantTable } from '../api/types'
import { durationSince, statusMeta, timeAgo } from '../lib/status'
import { StatusBadge } from './StatusBadge'

interface TableCardProps {
  table: RestaurantTable
  busy?: boolean
  onClean: (table: RestaurantTable) => void
  onRequestCleaning: (table: RestaurantTable) => void
}

export function TableCard({ table, busy, onClean, onRequestCleaning }: TableCardProps) {
  const meta = statusMeta[table.status]

  return (
    <div
      className={`flex flex-col gap-3 rounded-xl border border-slate-800 bg-slate-900/60 p-4 ring-1 ${meta.ring}`}
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="text-lg font-semibold text-slate-100">{table.table_number}</p>
          <p className="text-xs text-slate-400">
            {table.section ?? 'Unassigned'} · seats {table.capacity}
          </p>
        </div>
        <StatusBadge status={table.status} />
      </div>

      <dl className="grid grid-cols-3 gap-2 text-center">
        <div className="rounded-lg bg-slate-950/60 py-1.5">
          <dt className="text-[10px] uppercase tracking-wide text-slate-500">People</dt>
          <dd className="text-sm font-semibold tabular-nums">{table.people_count}</dd>
        </div>
        <div className="rounded-lg bg-slate-950/60 py-1.5">
          <dt className="text-[10px] uppercase tracking-wide text-slate-500">Plates</dt>
          <dd className="text-sm font-semibold tabular-nums">{table.plate_count}</dd>
        </div>
        <div className="rounded-lg bg-slate-950/60 py-1.5">
          <dt className="text-[10px] uppercase tracking-wide text-slate-500">Food</dt>
          <dd className="text-sm font-semibold">{table.food_present ? 'Yes' : 'No'}</dd>
        </div>
      </dl>

      <p className="text-xs text-slate-500">
        {table.status === 'OCCUPIED'
          ? `Seated ${durationSince(table.occupied_since)}`
          : `Updated ${timeAgo(table.last_detection_at)}`}
      </p>

      <div className="mt-auto flex gap-2">
        {table.status === 'DIRTY' && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onClean(table)}
            className="flex-1 rounded-lg bg-emerald-500 px-3 py-1.5 text-sm font-medium text-slate-950 transition hover:bg-emerald-400 disabled:opacity-50"
          >
            {busy ? 'Saving…' : 'Mark clean'}
          </button>
        )}
        {(table.status === 'EMPTY' || table.status === 'CLEAN') && (
          <button
            type="button"
            disabled={busy}
            onClick={() => onRequestCleaning(table)}
            className="flex-1 rounded-lg border border-slate-700 px-3 py-1.5 text-sm font-medium text-slate-300 transition hover:border-slate-500 hover:text-slate-100 disabled:opacity-50"
          >
            {busy ? 'Saving…' : 'Request cleaning'}
          </button>
        )}
        {table.status === 'OCCUPIED' && (
          <p className="flex-1 rounded-lg border border-slate-800 px-3 py-1.5 text-center text-xs text-slate-500">
            Guest seated
          </p>
        )}
      </div>
    </div>
  )
}
