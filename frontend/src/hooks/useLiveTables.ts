import { useEffect, useState } from 'react'
import { getToken, WS_URL } from '../api/client'
import type { RestaurantTable } from '../api/types'

interface LiveTableState {
  tables: RestaurantTable[]
  connected: boolean
  /** Increments on every task_update frame so pages can refetch tasks. */
  taskEventCount: number
  /** Merge a REST response so the UI stays correct if the socket is down. */
  mergeTable: (table: RestaurantTable) => void
}

function sortTables(tables: RestaurantTable[]): RestaurantTable[] {
  return [...tables].sort((a, b) => a.table_number.localeCompare(b.table_number))
}

function upsert(current: RestaurantTable[], table: RestaurantTable): RestaurantTable[] {
  const next = current.filter((item) => item.id !== table.id)
  next.push(table)
  return next
}

export function useLiveTables(): LiveTableState {
  const [tables, setTables] = useState<RestaurantTable[]>([])
  const [connected, setConnected] = useState(false)
  const [taskEventCount, setTaskEventCount] = useState(0)

  useEffect(() => {
    const token = getToken()
    if (!token) return

    let socket: WebSocket | null = null
    let retryTimer: number | undefined
    let closed = false

    const connect = () => {
      socket = new WebSocket(`${WS_URL}/api/v1/ws/tables?token=${encodeURIComponent(token)}`)

      socket.onopen = () => setConnected(true)

      socket.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data) as {
            type: string
            tables?: RestaurantTable[]
            table?: RestaurantTable
          }
          if (message.type === 'snapshot' && message.tables) {
            setTables(sortTables(message.tables))
          } else if (message.type === 'table_update' && message.table) {
            setTables((current) => sortTables(upsert(current, message.table!)))
          } else if (message.type === 'task_update') {
            setTaskEventCount((count) => count + 1)
          }
        } catch {
          // Ignore malformed frames.
        }
      }

      socket.onclose = () => {
        setConnected(false)
        if (!closed) retryTimer = window.setTimeout(connect, 3000)
      }

      socket.onerror = () => socket?.close()
    }

    connect()

    return () => {
      closed = true
      if (retryTimer) window.clearTimeout(retryTimer)
      socket?.close()
    }
  }, [])

  const mergeTable = (table: RestaurantTable) =>
    setTables((current) => sortTables(upsert(current, table)))

  return { tables, connected, taskEventCount, mergeTable }
}
