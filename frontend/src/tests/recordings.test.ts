import { describe, expect, it, vi } from 'vitest'
import { activeRecordingIds, deleteSessionRecordings, deletedRecordingCount } from '../lib/recordings'

const responses = [
  { id: 'r1', seq: 1, recording_id: 'rec-1', recording_status: 'uploaded' },
  { id: 'r2', seq: 2, recording_id: 'rec-2', recording_status: 'uploaded' },
  { id: 'r3', seq: 3, recording_id: 'rec-3', recording_status: 'deleted' },
  { id: 'r4', seq: 4, recording_id: null, recording_status: null },
  { id: 'r5', seq: 5, recording_id: 'rec-1', recording_status: 'uploaded' },
]

describe('recording deletion helpers', () => {
  it('collects unique active recordings and counts deleted ones', () => {
    expect(activeRecordingIds(responses)).toEqual(['rec-1', 'rec-2'])
    expect(deletedRecordingCount(responses)).toBe(1)
  })

  it('deletes every active recording and reports partial failures', async () => {
    const remove = vi.fn(async (id: string) => {
      if (id === 'rec-2') throw new Error('网络中断')
    })
    const result = await deleteSessionRecordings(responses, remove)
    expect(remove.mock.calls.map(([id]) => id)).toEqual(['rec-1', 'rec-2'])
    expect(result).toEqual({
      total: 2,
      deleted: ['rec-1'],
      failed: [{ id: 'rec-2', message: '网络中断' }],
    })
  })

  it('treats already-deleted 404 responses as deleted and continues', async () => {
    const remove = vi.fn(async (id: string) => {
      if (id === 'rec-1') throw Object.assign(new Error('Recording not found'), { status: 404 })
    })
    const result = await deleteSessionRecordings(responses, remove)
    expect(result.deleted).toEqual(['rec-1', 'rec-2'])
    expect(result.failed).toEqual([])
  })

  it('returns an empty result when no active recordings exist', async () => {
    const remove = vi.fn()
    const result = await deleteSessionRecordings([
      { id: 'r1', recording_id: null, recording_status: null },
      { id: 'r2', recording_id: 'rec-x', recording_status: 'deleted' },
    ], remove)
    expect(remove).not.toHaveBeenCalled()
    expect(result).toEqual({ total: 0, deleted: [], failed: [] })
  })
})
