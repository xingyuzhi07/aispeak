export async function startCapture(ws: WebSocket) {
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  })
  let context: AudioContext | null = null
  try {
    context = new AudioContext()
    if (context.state === 'suspended') void context.resume().catch(() => undefined)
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
        try {
          source.disconnect()
          node.disconnect()
        } catch {
          // Nodes may already be disconnected when cleanup runs twice.
        }
        if (context && context.state !== 'closed') await context.close().catch(() => undefined)
      },
    }
  } catch (error) {
    stream.getTracks().forEach((track) => track.stop())
    if (context && context.state !== 'closed') await context.close().catch(() => undefined)
    throw error
  }
}
