export async function startCapture(ws: WebSocket) {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  })
  const context = new AudioContext()
  await context.audioWorklet.addModule('./audio/pcm-capture.worklet.js')
  const source = context.createMediaStreamSource(stream)
  const node = new AudioWorkletNode(context, 'pcm-capture')
  node.port.onmessage = (event) => {
    if (ws.readyState === WebSocket.OPEN) ws.send(event.data)
  }
  source.connect(node)
  node.connect(context.destination)
  return {
    async stop() {
      stream.getTracks().forEach((track) => track.stop())
      source.disconnect()
      node.disconnect()
      await context.close()
    },
  }
}
