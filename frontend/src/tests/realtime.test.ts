import { describe, expect, it, vi } from 'vitest'
import { RealtimeReconnect, replacePcmPlayer, waitForAttach } from '../audio/realtime'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

function fakeSocket(readyState = 1) {
  const listeners = new Map<string, Set<(event: any) => void>>()
  return {
    readyState,
    addEventListener(type: string, listener: (event: any) => void) {
      const set = listeners.get(type) ?? new Set()
      set.add(listener)
      listeners.set(type, set)
    },
    removeEventListener(type: string, listener: (event: any) => void) {
      listeners.get(type)?.delete(listener)
    },
    emit(type: string, event: any = {}) {
      listeners.get(type)?.forEach((listener) => listener(event))
    },
  } as unknown as WebSocket & { emit: (type: string, event?: any) => void }
}

describe('RealtimeReconnect', () => {
  it('recovers after transient failures', async () => {
    const statuses: string[] = []
    const connect = vi.fn()
      .mockRejectedValueOnce(new Error('offline'))
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce(undefined)
    const reconnect = new RealtimeReconnect(connect, (message) => statuses.push(message), 3, () => 0)
    await reconnect.start()
    await flush()
    await flush()
    expect(connect).toHaveBeenCalledTimes(3)
    expect(statuses.at(-1)).toBe('')
  })

  it('stops after three reconnect attempts without a fourth retry', async () => {
    const statuses: string[] = []
    const connect = vi.fn().mockRejectedValue(new Error('offline'))
    const reconnect = new RealtimeReconnect(connect, (message) => statuses.push(message), 3, () => 0)
    await reconnect.start()
    await flush()
    await flush()
    await flush()
    await flush()
    expect(connect).toHaveBeenCalledTimes(4)
    expect(statuses.at(-1)).toContain('已重连 3 次')
    expect(statuses.at(-1)).toContain('录音后上传分析')
  })

  it('degrades immediately when the realtime ticket is quota-limited (429)', async () => {
    const statuses: string[] = []
    const limited = Object.assign(new Error('Monthly realtime quota exceeded'), { status: 429 })
    const connect = vi.fn().mockRejectedValue(limited)
    const reconnect = new RealtimeReconnect(connect, (message) => statuses.push(message), 3, () => 0)
    await reconnect.start()
    await flush()
    await flush()
    expect(connect).toHaveBeenCalledTimes(1)
    expect(statuses.at(-1)).toContain('已切换录音后上传分析')
  })

  it('does not reconnect after intentional stop', async () => {
    const connect = vi.fn().mockRejectedValue(new Error('offline'))
    const reconnect = new RealtimeReconnect(connect, () => undefined, 3, () => 0)
    await reconnect.start()
    reconnect.stop()
    await flush()
    expect(connect).toHaveBeenCalledTimes(1)
  })

  it('degrades immediately without retrying when realtime is unavailable', async () => {
    const statuses: string[] = []
    const unavailable = Object.assign(new Error('实时反馈服务暂时不可用'), { status: 503, code: 'REALTIME_UNAVAILABLE' })
    const connect = vi.fn().mockRejectedValue(unavailable)
    const reconnect = new RealtimeReconnect(connect, (message) => statuses.push(message), 3, () => 0)
    await reconnect.start()
    await flush()
    await flush()
    expect(connect).toHaveBeenCalledTimes(1)
    expect(statuses.at(-1)).toContain('实时语音暂不可用')
    expect(statuses.at(-1)).toContain('上传分析')
  })

  it('closes every previous PcmPlayer before replacement', async () => {
    const closed: string[] = []
    const makePlayer = (id: string) => ({ id, close: vi.fn(async () => { closed.push(id) }) }) as any
    const first = makePlayer('first')
    const second = makePlayer('second')
    const third = makePlayer('third')
    expect(await replacePcmPlayer(first, () => second)).toBe(second)
    expect(await replacePcmPlayer(second, () => third)).toBe(third)
    expect(closed).toEqual(['first', 'second'])
  })
})

describe('waitForAttach', () => {
  it('resolves only after the session_attached event', async () => {
    const socket = fakeSocket()
    let settled = false
    const pending = waitForAttach(socket as any, 1000).then(() => { settled = true })
    await flush()
    expect(settled).toBe(false)
    socket.emit('message', { data: JSON.stringify({ action: 'input.transcript.updated', data: { text: 'hi' } }) })
    await flush()
    expect(settled).toBe(false)
    socket.emit('message', { data: JSON.stringify({ action: 'session_attached', data: { session_id: 's1' } }) })
    await pending
    expect(settled).toBe(true)
  })

  it('rejects when the socket closes before attach', async () => {
    const socket = fakeSocket()
    const pending = waitForAttach(socket as any, 1000)
    socket.emit('close')
    await expect(pending).rejects.toThrow('实时连接已关闭')
  })

  it('rejects immediately for an already closed socket', async () => {
    await expect(waitForAttach(fakeSocket(3) as any, 1000)).rejects.toThrow('实时连接已关闭')
  })
})
