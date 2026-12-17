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
export async function replacePcmPlayer<T extends { close: () => Promise<void> }>(current: T | null, create: () => T): Promise<T> {
  if (current) await current.close()
  return create()
}

export class RealtimeReconnect {
  private attempts = 0
  private stopped = false
  private timer?: ReturnType<typeof setTimeout>

  private connect: () => Promise<void>
  private onStatus: (message: string) => void
  private maxAttempts: number
  private backoff: (attempt: number) => number

  constructor(connect: () => Promise<void>, onStatus: (message: string) => void, maxAttempts = 3, backoff: (attempt: number) => number = (attempt) => attempt * 500) {
    this.connect = connect
    this.onStatus = onStatus
    this.maxAttempts = maxAttempts
    this.backoff = backoff
  }

  async start() {
    this.stopped = false
    this.attempts = 0
    await this.connectOnce()
  }

  handleDisconnect() {
    if (this.stopped) return
    if (this.attempts >= this.maxAttempts) {
      this.onStatus(`实时连接失败，已重连 ${this.maxAttempts} 次，已切换录音后上传分析。`)
      return
    }
    this.attempts += 1
    this.onStatus(`实时连接中断，正在重连 ${this.attempts} / ${this.maxAttempts}`)
    this.timer = setTimeout(() => { void this.connectOnce() }, this.backoff(this.attempts))
  }

  stop() {
    this.stopped = true
    if (this.timer) clearTimeout(this.timer)
    this.timer = undefined
  }

  private async connectOnce() {
    if (this.stopped) return
    try {
      await this.connect()
      if (!this.stopped) {
        this.attempts = 0
        this.onStatus('')
      }
    } catch {
      this.handleDisconnect()
    }
  }
}
