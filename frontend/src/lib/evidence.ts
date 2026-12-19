export type EvidenceKind = 'strength' | 'improvement'

export interface EvidenceInput {
  id: string
  text: string
  kind: EvidenceKind
}

export interface TranscriptSegment {
  text: string
  kind: 'plain' | EvidenceKind
  evidenceId?: string
}

export function normalizeEvidenceText(text: string): string {
  return text.replace(/\s+/g, ' ').trim()
}

interface NormalizedTranscript {
  text: string
  starts: number[]
  ends: number[]
}

/**
 * Collapses all whitespace runs to single spaces while keeping a map back to the
 * original transcript offsets, so evidence that spans newlines (for example
 * across multi-item responses) still highlights the exact original text.
 */
function normalizeWithMap(source: string): NormalizedTranscript {
  let text = ''
  const starts: number[] = []
  const ends: number[] = []
  let index = 0
  while (index < source.length) {
    const char = source[index]
    if (/\s/.test(char)) {
      const runStart = index
      while (index < source.length && /\s/.test(source[index])) index += 1
      if (text.length > 0) {
        text += ' '
        starts.push(runStart)
        ends.push(index)
      }
      continue
    }
    text += char
    starts.push(index)
    ends.push(index + 1)
    index += 1
  }
  while (text.endsWith(' ')) {
    text = text.slice(0, -1)
    starts.pop()
    ends.pop()
  }
  return { text, starts, ends }
}

interface CandidateRange {
  start: number
  end: number
  kind: EvidenceKind
  evidenceId: string
}

const priority: Record<EvidenceKind, number> = { strength: 0, improvement: 1 }

export function buildTranscriptSegments(transcript: string, evidence: EvidenceInput[]): TranscriptSegment[] {
  if (!transcript) return []
  const normalized = normalizeWithMap(transcript)
  const candidates: CandidateRange[] = []
  const ordered = [...evidence].sort((a, b) =>
    priority[a.kind] - priority[b.kind] || b.text.length - a.text.length || a.id.localeCompare(b.id))

  ordered.forEach((entry) => {
    const needle = normalizeEvidenceText(entry.text)
    if (!needle) return
    let from = 0
    while (from <= normalized.text.length - needle.length) {
      const match = normalized.text.indexOf(needle, from)
      if (match < 0) break
      const start = normalized.starts[match]
      const end = normalized.ends[match + needle.length - 1]
      if (typeof start === 'number' && typeof end === 'number' && end > start) {
        candidates.push({ start, end, kind: entry.kind, evidenceId: entry.id })
      }
      from = match + Math.max(1, needle.length)
    }
  })

  candidates.sort((a, b) =>
    a.start - b.start
    || priority[a.kind] - priority[b.kind]
    || (b.end - b.start) - (a.end - a.start))

  const accepted: CandidateRange[] = []
  candidates.forEach((candidate) => {
    if (accepted.some((range) => candidate.start < range.end && candidate.end > range.start)) return
    accepted.push(candidate)
  })
  accepted.sort((a, b) => a.start - b.start)

  const segments: TranscriptSegment[] = []
  let cursor = 0
  accepted.forEach((range) => {
    if (range.start > cursor) segments.push({ text: transcript.slice(cursor, range.start), kind: 'plain' })
    segments.push({ text: transcript.slice(range.start, range.end), kind: range.kind, evidenceId: range.evidenceId })
    cursor = range.end
  })
  if (cursor < transcript.length) segments.push({ text: transcript.slice(cursor), kind: 'plain' })
  return segments
}
