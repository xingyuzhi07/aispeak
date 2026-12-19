import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '../api/client'
import { deleteRecording, fetchReports, submitResponse } from '../api/practice'

vi.mock('../api/client', () => ({ api: vi.fn() }))

describe('practice report API wrappers', () => {
  beforeEach(() => { vi.mocked(api).mockReset() })

  it('passes cursor pagination to GET /reports', async () => {
    vi.mocked(api).mockResolvedValue({ reports: [], next_cursor: null })
    await fetchReports()
    await fetchReports('cursor-abc')
    expect(vi.mocked(api).mock.calls.map((call) => call[0])).toEqual(['/reports', '/reports?cursor=cursor-abc'])
  })

  it('deletes a recording with DELETE /recordings/{id}', async () => {
    vi.mocked(api).mockResolvedValue(undefined)
    await deleteRecording('rec-123')
    expect(vi.mocked(api)).toHaveBeenCalledWith('/recordings/rec-123', { method: 'DELETE' })
  })

  it('submits a response idempotently without re-uploading', async () => {
    vi.mocked(api).mockResolvedValue({ session_id: 's1', status: 'processing', job_id: 'j1' })
    await submitResponse('resp-1')
    expect(vi.mocked(api)).toHaveBeenCalledWith('/responses/resp-1/submit', {
      method: 'POST',
      headers: { 'Idempotency-Key': 'resp-1' },
    })
  })
})
