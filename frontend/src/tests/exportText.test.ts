import { describe, expect, it, vi } from 'vitest'
import { buildPracticeExportText } from '../lib/exportText'
import type { PracticeReport } from '../api/practice'

const report: PracticeReport = {
  id: 'report-1',
  session_id: 'session-1',
  question_id: 'question-1',
  schema_version: 'report.v1',
  title: 'A test title',
  exam: 'ielts',
  task_type: 'ielts_part_1',
  scope: 'single_response',
  raw_score_estimate: null,
  section_band_estimate: null,
  confidence: 'medium',
  metrics: { duration_ms: 46000, word_count: 120, wpm: 130 },
  dimensions: [],
  strengths: [{ text: 'Clear reason', evidence: 'because I like it' }],
  improvements: [{
    dimension: 'fluency_coherence', priority: 1, evidence: 'because I like it', issue: 'Short reason',
    suggestion: 'Add an example', rewrite: 'because I like it, for example parks', next_drill: 'Retry with one example',
    citation_ids: ['abcdef123456'],
  }],
  citations: [{ id: 'abcdef123456', title: 'Speaking Guide', source_url: 'self-authored', rubric_version: 'v1', score: 0.5 }],
  unassessed_dimensions: ['pronunciation'],
  prompt_version: 'prompt_v1',
  rubric_version: 'rubric_v1',
  model_id: 'deepseek-flash',
  model_version: 'deepseek-flash',
  created_at: '2026-12-19T08:00:00.000Z',
  transcript: 'I like it because I like it.',
  disclaimer: 'AI 练习反馈，非官方成绩。',
}

describe('practice export text', () => {
  it('formats report sections without leaking unrelated data', () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-19T09:00:00'))
    const text = buildPracticeExportText([report])
    vi.useRealTimers()
    expect(text).toContain('AISpeak爱说 · 练习文本导出')
    expect(text).toContain('报告数量：1')
    expect(text).toContain('A test title')
    expect(text).toContain('考试与题型：IELTS · Part 1')
    expect(text).toContain('【亮点】')
    expect(text).toContain('原话证据：because I like it')
    expect(text).toContain('【优先改进】')
    expect(text).toContain('保持原意的改写：because I like it, for example parks')
    expect(text).toContain('#abcdef12 Speaking Guide')
    expect(text).toContain('【未评估维度】pronunciation')
    expect(text).toContain('【原始转写】')
    expect(text).toContain('AI 练习反馈，非官方成绩。')
  })

  it('handles empty report lists and missing sections', () => {
    expect(buildPracticeExportText([])).toContain('暂无真实练习报告。')
    const sparse = { ...report, strengths: [], improvements: [], citations: [], transcript: null, unassessed_dimensions: [] }
    const text = buildPracticeExportText([sparse])
    expect(text).toContain('本次报告未提供亮点反馈。')
    expect(text).toContain('本次报告没有优先改进项。')
    expect(text).toContain('本次报告没有外部教学引用。')
    expect(text).toContain('（本次报告未包含转写文本）')
  })
})
