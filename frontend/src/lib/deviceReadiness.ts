import { normalizeActorEmail } from './localActor'

export const DEVICE_READINESS_KEY = 'aispeak-device-readiness-v1'
export const RECORDING_MIME_TYPES = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus'] as const

export interface DeviceReadinessRecord {
  passedAt: number
  peakDb: number | null
  mimeType: string
}

export type MicrophonePermissionState = 'granted' | 'denied' | 'prompt' | 'unknown'

interface StoredRoot {
  version: 1
  users: Record<string, DeviceReadinessRecord>
}

type UserMap = Record<string, DeviceReadinessRecord>

// Keeps the current-tab state usable when localStorage is blocked or full.
let memoryUsers: UserMap = {}
let lastWriteFailed = false

function isRecord(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function validRecord(value: unknown): value is DeviceReadinessRecord {
  if (!isRecord(value)) return false
  const { passedAt, peakDb, mimeType } = value
  if (typeof passedAt !== 'number' || !Number.isFinite(passedAt) || passedAt <= 0) return false
  if (peakDb !== null && (typeof peakDb !== 'number' || !Number.isFinite(peakDb))) return false
  return typeof mimeType === 'string' && mimeType.length > 0 && mimeType.length <= 100
}

function readUsers(): UserMap {
  if (lastWriteFailed) return { ...memoryUsers }
  let raw: string | null
  try {
    if (typeof localStorage === 'undefined') {
      lastWriteFailed = true
      return { ...memoryUsers }
    }
    raw = localStorage.getItem(DEVICE_READINESS_KEY)
  } catch {
    lastWriteFailed = true
    return { ...memoryUsers }
  }
  if (!raw) {
    memoryUsers = {}
    return {}
  }
  try {
    const parsed: unknown = JSON.parse(raw)
    if (!isRecord(parsed) || parsed.version !== 1 || !isRecord(parsed.users)) {
      memoryUsers = {}
      return {}
    }
    const users: UserMap = {}
    Object.entries(parsed.users).forEach(([email, value]) => {
      const key = normalizeActorEmail(email)
      if (key && validRecord(value)) {
        users[key] = { passedAt: value.passedAt, peakDb: value.peakDb, mimeType: value.mimeType }
      }
    })
    memoryUsers = { ...users }
    return users
  } catch {
    memoryUsers = {}
    return {}
  }
}

function writeUsers(users: UserMap): boolean {
  memoryUsers = { ...users }
  try {
    if (typeof localStorage === 'undefined') {
      lastWriteFailed = true
      return false
    }
    const root: StoredRoot = { version: 1, users }
    localStorage.setItem(DEVICE_READINESS_KEY, JSON.stringify(root))
    lastWriteFailed = false
    return true
  } catch {
    lastWriteFailed = true
    return false
  }
}

export function detectRecordingMimeType(): string | null {
  try {
    if (typeof MediaRecorder === 'undefined' || typeof MediaRecorder.isTypeSupported !== 'function') return null
    return RECORDING_MIME_TYPES.find((type) => MediaRecorder.isTypeSupported(type)) ?? null
  } catch {
    return null
  }
}

export function mediaEnvironmentReady(): boolean {
  if (typeof window === 'undefined' || !window.isSecureContext) return false
  if (typeof navigator === 'undefined' || typeof navigator.mediaDevices?.getUserMedia !== 'function') return false
  return detectRecordingMimeType() !== null
}

export async function microphonePermissionState(): Promise<MicrophonePermissionState> {
  try {
    if (typeof navigator === 'undefined' || !navigator.permissions?.query) return 'unknown'
    const status = await navigator.permissions.query({ name: 'microphone' as PermissionName })
    return status.state
  } catch {
    return 'unknown'
  }
}

export function getDeviceReadiness(email?: string | null): DeviceReadinessRecord | null {
  const key = normalizeActorEmail(email)
  if (!key) return null
  return readUsers()[key] ?? null
}

export function saveDeviceReadiness(email: string | null | undefined, input: { peakDb: number | null; mimeType: string }): boolean {
  const key = normalizeActorEmail(email)
  if (!key || !input.mimeType) return false
  const users = readUsers()
  users[key] = {
    passedAt: Date.now(),
    peakDb: typeof input.peakDb === 'number' && Number.isFinite(input.peakDb) ? input.peakDb : null,
    mimeType: input.mimeType,
  }
  return writeUsers(users)
}

export function clearDeviceReadiness(email?: string | null): boolean {
  const key = normalizeActorEmail(email)
  if (!key) return false
  const users = readUsers()
  if (!(key in users)) return false
  delete users[key]
  writeUsers(users)
  return true
}

/**
 * A stored pass stays valid until browser capabilities change, the browser goes
 * offline, the microphone permission is explicitly denied, or a practice fails.
 * Keeping it while permission is "prompt" avoids repeating the device check for
 * every question in browsers that do not remember media grants; the actual
 * recording call will still ask the browser once if it requires a fresh grant.
 */
export async function isDeviceReady(email?: string | null): Promise<boolean> {
  const record = getDeviceReadiness(email)
  if (!record) return false
  if (!mediaEnvironmentReady()) return false
  if (detectRecordingMimeType() !== record.mimeType) return false
  if (typeof navigator === 'undefined' || navigator.onLine === false) return false
  return (await microphonePermissionState()) !== 'denied'
}
