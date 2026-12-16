class PcmCaptureProcessor extends AudioWorkletProcessor {
  constructor() {
    super()
    this.inputTail = []
    this.cursor = 0
    this.resampled = []
  }
  process(inputs) {
    const channel = inputs[0]?.[0]
    if (!channel) return true
    this.inputTail.push(...channel)
    while (this.cursor + 1 < this.inputTail.length) {
      const left = Math.floor(this.cursor)
      const fraction = this.cursor - left
      this.resampled.push(this.inputTail[left] * (1 - fraction) + this.inputTail[left + 1] * fraction)
      this.cursor += sampleRate / 16000
    }
    const consumed = Math.floor(this.cursor)
    if (consumed > 0) {
      this.inputTail = this.inputTail.slice(consumed)
      this.cursor -= consumed
    }
    while (this.resampled.length >= 320) {
      const frame = this.resampled.splice(0, 320)
      const pcm = new Int16Array(320)
      frame.forEach((sample, index) => {
        const clipped = Math.max(-1, Math.min(1, sample))
        pcm[index] = clipped < 0 ? clipped * 32768 : clipped * 32767
      })
      this.port.postMessage(pcm.buffer, [pcm.buffer])
    }
    return true
  }
}
registerProcessor('pcm-capture', PcmCaptureProcessor)
