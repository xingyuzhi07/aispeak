import { beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '../api/client'
import { fetchAllQuestions } from '../api/questions'

vi.mock('../api/client', () => ({ api: vi.fn() }))

function question(id: string) {
  return {
    id, exam: 'ielts', task_type: 'ielts_part_1', title: id, topic: 'test', difficulty: 1,
    instructions: { allowed_modes: ['guided'] }, scoring_points: [], items: [{ seq: 1, prompt_text: id, prep_seconds: 0, speak_seconds: 35 }],
  }
}

describe('fetchAllQuestions', () => {
  beforeEach(() => { vi.mocked(api).mockReset() })

  it('follows next_cursor and deduplicates question IDs', async () => {
    vi.mocked(api)
      .mockResolvedValueOnce({ questions: [question('one'), question('two')], next_cursor: 'page-two' })
      .mockResolvedValueOnce({ questions: [question('two'), question('three')], next_cursor: 'page-three' })
      .mockResolvedValueOnce({ questions: [question('four')], next_cursor: null })
    const result = await fetchAllQuestions()
    expect(result.map((item) => item.id)).toEqual(['one', 'two', 'three', 'four'])
    expect(vi.mocked(api).mock.calls.map((call) => call[0])).toEqual(['/questions', '/questions?cursor=page-two', '/questions?cursor=page-three'])
  })
})
