import { mkdirSync, writeFileSync } from 'node:fs'
import { resolve } from 'node:path'

export default function globalSetup() {
  const directory = resolve(process.cwd(), 'test-results')
  mkdirSync(directory, { recursive: true })
  const samples = 3200
  const buffer = Buffer.alloc(44 + samples * 2)
  buffer.write('RIFF', 0)
  buffer.writeUInt32LE(buffer.length - 8, 4)
  buffer.write('WAVEfmt ', 8)
  buffer.writeUInt32LE(16, 16)
  buffer.writeUInt16LE(1, 20)
  buffer.writeUInt16LE(1, 22)
  buffer.writeUInt32LE(16000, 24)
  buffer.writeUInt32LE(32000, 28)
  buffer.writeUInt16LE(2, 32)
  buffer.writeUInt16LE(16, 34)
  buffer.write('data', 36)
  buffer.writeUInt32LE(samples * 2, 40)
  for (let index = 0; index < samples; index += 1) {
    buffer.writeInt16LE(Math.round(Math.sin(index * 440 * Math.PI * 2 / 16000) * 10000), 44 + index * 2)
  }
  writeFileSync(resolve(directory, 'short-silence.wav'), buffer)
}
