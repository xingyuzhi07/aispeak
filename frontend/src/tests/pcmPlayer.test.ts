import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { PcmPlayer } from '../audio/PcmPlayer'

class FakeAudioContext {
  currentTime = 1
  destination = {}
  sources: any[] = []

  createBuffer(_channels: number, samples: number, _rate: number) {
    return { duration: samples / 48000, copyToChannel: vi.fn() }
  }

  createBufferSource() {
    const source = {
      buffer: null,
      onended: null as null | (() => void),
      connect: vi.fn(),
      start: vi.fn(),
      stop: vi.fn(function (this: any) { this.onended?.() }),
    }
    this.sources.push(source)
    return source
  }

  close = vi.fn().mockResolvedValue(undefined)
}

describe('PcmPlayer', () => {
  beforeEach(() => { vi.stubGlobal('AudioContext', FakeAudioContext) })
  afterEach(() => { vi.unstubAllGlobals() })

  it('emits chunk and final completion receipts after queued audio drains', async () => {
    const receipts: any[] = []
    const player = new PcmPlayer((event) => receipts.push(event))
    const ref = { run_id: 'run', turn_id: 'turn', chunk_id: 'chunk' }
    player.setContext(ref)
    await player.enqueue(new ArrayBuffer(960))
    player.markDone(ref)
    expect(receipts).toEqual([])
    const context = (player as any).context as FakeAudioContext
    context.sources[0].onended()
    expect(receipts.map((event) => event.action)).toEqual(['playback.chunk.completed', 'playback.completed'])
  })

  it('stops queued audio and emits exactly one stopped receipt without chunk completion', async () => {
    const receipts: any[] = []
    const player = new PcmPlayer((event) => receipts.push(event))
    const ref = { run_id: 'run', turn_id: 'turn', chunk_id: 'chunk' }
    player.setContext(ref)
    await player.enqueue(new ArrayBuffer(960))
    player.stop('run', 'turn')
    player.stop('run', 'turn')
    expect(receipts).toHaveLength(1)
    expect(receipts[0]).toMatchObject({ action: 'playback.stopped', run_id: 'run', turn_id: 'turn', played_audio_ms: 0 })
  })

  it('includes already completed chunks in interrupted played_audio_ms', async () => {
    const receipts: any[] = []
    const player = new PcmPlayer((event) => receipts.push(event))
    const ref = { run_id: 'run', turn_id: 'turn', chunk_id: 'chunk' }
    const context = (player as any).context as FakeAudioContext
    player.setContext(ref)
    await player.enqueue(new ArrayBuffer(960))
    context.sources[0].onended()
    await player.enqueue(new ArrayBuffer(960))
    context.currentTime = 1.075
    player.markDone(ref)
    player.stop('run', 'turn')
    const stopped = receipts.find((event) => event.action === 'playback.stopped')
    expect(stopped).toMatchObject({ action: 'playback.stopped', run_id: 'run', turn_id: 'turn' })
    expect(stopped.played_audio_ms).toBe(15)
    expect(receipts.some((event) => event.action === 'playback.completed')).toBe(false)
  })

  it('completes active queued chunks when audio.done uses a different turn key', async () => {
    const receipts: any[] = []
    const player = new PcmPlayer((event) => receipts.push(event))
    const ref = { run_id: 'run', turn_id: 'turn-a', chunk_id: 'chunk' }
    const context = (player as any).context as FakeAudioContext
    player.setContext(ref)
    await player.enqueue(new ArrayBuffer(960))
    player.markDone({ run_id: 'run', turn_id: 'turn-b' })
    context.sources[0].onended()
    expect(receipts.map((event) => event.action)).toEqual(['playback.chunk.completed', 'playback.completed'])
    expect(receipts[1]).toMatchObject({ action: 'playback.completed', run_id: 'run', turn_id: 'turn-a' })
  })
})
