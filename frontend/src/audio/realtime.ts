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

/**
 * Resolves only after MOSS confirms `session_attached`. Reconnect attempts must not
 * reset until the socket is actually usable, otherwise an immediate close would loop forever.
 */
export function waitForAttach(socket: WebSocket, timeoutMs = 12000): Promise<void> {
  return new Promise((resolve, reject) => {
    let settled = false
    const finish = (error?: Error) => {
      if (settled) return
      settled = true
      clearTimeout(timer)
      socket.removeEventListener('message', onMessage)
      socket.removeEventListener('close', onClose)
      socket.removeEventListener('error', onError)
      if (error) reject(error)
      else resolve()
    }
    const onMessage = (event: MessageEvent) => {
      if (typeof event.data !== 'string') return
      try {
        const message = JSON.parse(event.data)
        if (message?.action === 'session_attached') finish()
      } catch {
        // Ignore non-JSON control frames.
      }
    }
    const onClose = () => finish(new Error('实时连接已关闭'))
    const onError = () => finish(new Error('实时连接异常'))
    const timer = setTimeout(() => finish(new Error('实时连接超时')), timeoutMs)
    socket.addEventListener('message', onMessage)
    socket.addEventListener('close', onClose)
    socket.addEventListener('error', onError)
    if (socket.readyState === 3) finish(new Error('实时连接已关闭'))
  })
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
      this.onStatus(`语音实时连接暂时不可用，已重连 ${this.maxAttempts} 次并切换为录音后上传分析。`)
      return
    }
    this.attempts += 1
    this.onStatus(`语音连接中断，正在恢复 ${this.attempts} / ${this.maxAttempts}`)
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
    } catch (error) {
      if (this.isUnavailable(error)) {
        this.stopped = true
        this.onStatus('实时语音暂不可用，已切换录音后上传分析。')
        return
      }
      this.handleDisconnect()
    }
  }

  private isUnavailable(error: unknown) {
    if (!error || typeof error !== 'object') return false
    const failure = error as { status?: number; code?: string }
    return failure.code === 'REALTIME_UNAVAILABLE' || failure.status === 503 || failure.status === 429
  }
}
