import { describe, expect, it, vi } from 'vitest'
import { RealtimeReconnect, replacePcmPlayer } from '../audio/realtime'

const flush = () => new Promise((resolve) => setTimeout(resolve, 0))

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

  it('does not reconnect after intentional stop', async () => {
    const connect = vi.fn().mockRejectedValue(new Error('offline'))
    const reconnect = new RealtimeReconnect(connect, () => undefined, 3, () => 0)
    await reconnect.start()
    reconnect.stop()
    await flush()
    expect(connect).toHaveBeenCalledTimes(1)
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
