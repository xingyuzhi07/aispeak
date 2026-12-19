import { describe, expect, it } from 'vitest'
import { buildTranscriptSegments, normalizeEvidenceText } from '../lib/evidence'

describe('transcript evidence segmentation', () => {
  it('highlights strength and improvement evidence as plain-text segments', () => {
    const transcript = 'My grandmother taught me how to make dumplings when I was young. At first it was very difficult, but I kept practicing every weekend.'
    const segments = buildTranscriptSegments(transcript, [
      { id: 's1', kind: 'strength', text: 'taught me how to make dumplings' },
      { id: 'i1', kind: 'improvement', text: 'very difficult, but I kept practicing' },
    ])
    expect(segments.map((segment) => segment.kind)).toEqual(['plain', 'strength', 'plain', 'improvement', 'plain'])
    expect(segments.map((segment) => segment.text).join('')).toBe(transcript)
    expect(segments.find((segment) => segment.kind === 'strength')?.evidenceId).toBe('s1')
    expect(segments.find((segment) => segment.kind === 'improvement')?.evidenceId).toBe('i1')
  })

  it('matches evidence across normalized whitespace and multi-item newlines', () => {
    const transcript = 'First answer about my hometown.\n\nSecond answer about   daily life.'
    const segments = buildTranscriptSegments(transcript, [
      { id: 'i1', kind: 'improvement', text: 'hometown. Second answer about daily' },
    ])
    const highlighted = segments.filter((segment) => segment.kind === 'improvement')
    expect(highlighted).toHaveLength(1)
    expect(highlighted[0].text).toBe('hometown.\n\nSecond answer about   daily')
    expect(segments.map((segment) => segment.text).join('')).toBe(transcript)
  })

  it('ignores missing evidence and keeps the transcript intact', () => {
    const transcript = 'Only a short answer.'
    expect(buildTranscriptSegments(transcript, [{ id: 'x', kind: 'strength', text: 'not present' }])).toEqual([
      { text: transcript, kind: 'plain' },
    ])
    expect(buildTranscriptSegments('', [{ id: 'x', kind: 'strength', text: 'x' }])).toEqual([])
  })

  it('prefers strength evidence when ranges overlap', () => {
    const transcript = 'one two three four'
    const segments = buildTranscriptSegments(transcript, [
      { id: 's1', kind: 'strength', text: 'two three' },
      { id: 'i1', kind: 'improvement', text: 'three four' },
    ])
    expect(segments.filter((segment) => segment.kind === 'strength').map((segment) => segment.text)).toEqual(['two three'])
    expect(segments.filter((segment) => segment.kind === 'improvement')).toEqual([])
    expect(segments.map((segment) => segment.text).join('')).toBe(transcript)
  })

  it('leaves markup-like transcript text literal and normalizes evidence safely', () => {
    const transcript = '<script>alert("x")</script> is transcript text'
    const segments = buildTranscriptSegments(transcript, [{ id: 'i1', kind: 'improvement', text: 'alert("x")' }])
    expect(segments.map((segment) => segment.text).join('')).toBe(transcript)
    expect(segments.find((segment) => segment.kind === 'improvement')?.text).toBe('alert("x")')
    expect(normalizeEvidenceText('  a \n  b  ')).toBe('a b')
  })
})
