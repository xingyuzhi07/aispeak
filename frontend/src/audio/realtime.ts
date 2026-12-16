import { api } from '../api/client'

const API_URL = String(import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000').replace(/\/$/, '')

export async function openRealtimeSession(sessionId: string, onEvent: (event: { action: string; data: Record<string, unknown> }) => void) {
  const grant = await api<{ ticket: string; ws_url: string }>(`/sessions/${sessionId}/realtime-ticket`, { method: 'POST' })
  const socket = new WebSocket(`${API_URL.replace(/^http/, 'ws')}${grant.ws_url}`)
  socket.binaryType = 'arraybuffer'
  socket.onmessage = (event) => {
    if (event.data instanceof ArrayBuffer) {
      onEvent({ action: '__binary__', data: { bytes: event.data } })
      return
    }
    const message = JSON.parse(event.data)
    if (message.action && message.data) onEvent(message)
  }
  return socket
}
