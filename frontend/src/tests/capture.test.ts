import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const state = vi.hoisted(() => ({
  getUserMedia: vi.fn(),
}))

class FakeTrack {
  readyState = 'live'
  stop = vi.fn(() => { this.readyState = 'ended' })
}

class FakeSource {
  connect = vi.fn()
  disconnect = vi.fn()
}

class FakeNode {
  connect = vi.fn()
  disconnect = vi.fn()
  port = { onmessage: null as ((event: MessageEvent) => void) | null }
}

class FakeAudioContext {
  state = 'running'
  destination = {}
  audioWorklet = { addModule: vi.fn(async () => undefined) }
  createMediaStreamSource = vi.fn(() => new FakeSource())
  close = vi.fn(async () => { this.state = 'closed' })
  resume = vi.fn(async () => undefined)
}

function makeStream() {
  const track = new FakeTrack()
  const stream = {
    track,
    getTracks: () => [track],
    getAudioTracks: () => [track],
  }
  return stream as unknown as MediaStream & { track: FakeTrack }
}

const originalGetUserMedia = navigator.mediaDevices?.getUserMedia

describe('startCapture stream ownership', () => {
  beforeEach(() => {
    vi.stubGlobal('AudioContext', FakeAudioContext)
    vi.stubGlobal('AudioWorkletNode', FakeNode)
    Object.defineProperty(navigator, 'mediaDevices', {
      configurable: true,
      value: { getUserMedia: state.getUserMedia },
    })
    state.getUserMedia.mockReset()
  })

  afterEach(() => {
    if (originalGetUserMedia) {
      Object.defineProperty(navigator, 'mediaDevices', {
        configurable: true,
        value: { getUserMedia: originalGetUserMedia },
      })
    }
  })

  it('reuses the recorder stream without requesting another microphone grant', async () => {
    const { startCapture } = await import('../audio/startCapture')
    const stream = makeStream()
    const socket = { readyState: 1, send: vi.fn() } as unknown as WebSocket
    const handle = await startCapture(socket, stream)
    expect(state.getUserMedia).not.toHaveBeenCalled()
    await handle.stop()
    expect(stream.track.stop).not.toHaveBeenCalled()
    expect(stream.track.readyState).toBe('live')
  })

  it('owns and stops a stream it acquires itself', async () => {
    const { startCapture } = await import('../audio/startCapture')
    const stream = makeStream()
    state.getUserMedia.mockResolvedValue(stream)
    const socket = { readyState: 1, send: vi.fn() } as unknown as WebSocket
    const handle = await startCapture(socket)
    expect(state.getUserMedia).toHaveBeenCalledTimes(1)
    expect(state.getUserMedia).toHaveBeenCalledWith({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } })
    await handle.stop()
    expect(stream.track.stop).toHaveBeenCalledTimes(1)
  })

  it('acquires a fresh stream when the provided stream has ended', async () => {
    const { startCapture } = await import('../audio/startCapture')
    const ended = makeStream()
    ended.track.readyState = 'ended'
    const fresh = makeStream()
    state.getUserMedia.mockResolvedValue(fresh)
    const socket = { readyState: 1, send: vi.fn() } as unknown as WebSocket
    const handle = await startCapture(socket, ended)
    expect(state.getUserMedia).toHaveBeenCalledTimes(1)
    await handle.stop()
    expect(ended.track.stop).not.toHaveBeenCalled()
    expect(fresh.track.stop).toHaveBeenCalledTimes(1)
  })
})
