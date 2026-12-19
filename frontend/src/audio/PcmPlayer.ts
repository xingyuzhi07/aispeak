type AudioRef = { run_id: string; turn_id: string; chunk_id: string }
type Playing = { source: AudioBufferSourceNode; ref: AudioRef; startTime: number; durationMs: number; cancelled: boolean }

export class PcmPlayer {
  private context = new AudioContext()
  private nextTime = 0
  private pendingContext?: AudioRef
  private playing = new Map<string, Playing[]>()
  private done = new Set<string>()
  private completedMs = new Map<string, number>()

  private receipt: (event: object) => void

  constructor(receipt: (event: object) => void) {
    this.receipt = receipt
    if (this.context.state === 'suspended') void this.context.resume().catch(() => undefined)
  }

  private key(runId: string, turnId: string) { return `${runId}:${turnId}` }
  setContext(ref: AudioRef) { this.pendingContext = ref }

  async enqueue(bytes: ArrayBuffer) {
    const ref = this.pendingContext
    if (!ref) throw new Error('Audio frame has no response.audio.context')
    const view = new DataView(bytes)
    const samples = new Float32Array(view.byteLength / 2)
    for (let index = 0; index < samples.length; index += 1) samples[index] = view.getInt16(index * 2, true) / 32768
    const buffer = this.context.createBuffer(1, samples.length, 48000)
    buffer.copyToChannel(samples, 0)
    const source = this.context.createBufferSource()
    source.buffer = buffer
    source.connect(this.context.destination)
    const key = this.key(ref.run_id, ref.turn_id)
    const startTime = Math.max(this.context.currentTime + 0.06, this.nextTime)
    const item: Playing = { source, ref, startTime, durationMs: buffer.duration * 1000, cancelled: false }
    const items = this.playing.get(key) ?? []
    items.push(item)
    this.playing.set(key, items)
    source.onended = () => {
      const remaining = (this.playing.get(key) ?? []).filter((candidate) => candidate !== item)
      if (remaining.length) this.playing.set(key, remaining)
      else this.playing.delete(key)
      if (!item.cancelled) {
        this.completedMs.set(key, (this.completedMs.get(key) ?? 0) + item.durationMs)
        this.receipt({ action: 'playback.chunk.completed', ...ref })
        this.completeIfPlayed(key, ref)
      }
    }
    source.start(startTime)
    this.nextTime = startTime + buffer.duration
  }

  markDone(ref: { run_id: string; turn_id: string }) {
    const key = this.key(ref.run_id, ref.turn_id)
    // Some provider events may identify the done signal with a different turn key than
    // the audio contexts; only when the key is unknown do we close out every active queue.
    if (!this.playing.has(key) && !this.completedMs.has(key) && this.playing.size > 0) {
      for (const activeKey of this.playing.keys()) this.done.add(activeKey)
      return
    }
    this.done.add(key)
    this.completeIfPlayed(key, ref)
  }

  stop(runId: string, turnId: string) {
    const key = this.key(runId, turnId)
    const items = this.playing.get(key) ?? []
    const wasDone = this.done.has(key)
    if (!items.length && !wasDone) return
    const alreadyPlayed = this.completedMs.get(key) ?? 0
    const playedMs = alreadyPlayed + items.reduce((total, item) => total + Math.max(0, Math.min(item.durationMs, (this.context.currentTime - item.startTime) * 1000)), 0)
    items.forEach((item) => { item.cancelled = true; item.source.stop() })
    this.playing.delete(key)
    this.done.delete(key)
    this.completedMs.delete(key)
    this.nextTime = this.context.currentTime + 0.05
    this.receipt({ action: 'playback.stopped', run_id: runId, turn_id: turnId, played_audio_ms: Math.round(playedMs) })
  }

  async close() {
    this.playing.forEach((items) => items.forEach((item) => { item.cancelled = true; item.source.stop() }))
    this.playing.clear()
    this.done.clear()
    this.completedMs.clear()
    await this.context.close()
  }

  private completeIfPlayed(key: string, ref: { run_id: string; turn_id: string }) {
    if (!this.done.has(key) || this.playing.has(key)) return
    this.done.delete(key)
    this.completedMs.delete(key)
    this.receipt({ action: 'playback.completed', run_id: ref.run_id, turn_id: ref.turn_id })
  }
}
