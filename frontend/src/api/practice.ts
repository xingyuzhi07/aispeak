import { api } from './client'
import { requireSupabase } from '../lib/supabase'
import type { PracticeMode } from '../types'

export type PracticeRules = {
  exam: 'ielts' | 'toefl'
  task_type: string
  mode: PracticeMode
  rubric_version: string
  prompt_version: string
  retry_focus_dimension?: string
  items: { seq: number; prompt_text: string; prompt_audio_path: string | null; prep_seconds: number; speak_seconds: number }[]
}
export type PracticeSession = {
  id: string
  question_id: string
  mode: PracticeMode
  status: 'ready' | 'preparing' | 'recording' | 'uploading' | 'submitted' | 'processing' | 'completed' | 'failed' | 'cancelled' | 'interrupted' | 'unscorable'
  rules_snapshot: PracticeRules
  question: { exam: 'ielts' | 'toefl'; task_type: string; title: string; topic: string; scoring_points: string[] }
  failure_code: string | null
  responses: { id: string; seq: number; status: string; transcript: string | null; recording_id: string | null; recording_status: string | null }[]
  report: { id: string } | null
}
export type ReportImprovement = { dimension: string; priority: number; evidence: string; issue: string; suggestion: string; rewrite: string; next_drill: string; citation_ids: string[] }
export type PracticeReport = {
  id: string
  session_id: string
  question_id: string
  schema_version: string
  title: string
  exam: 'ielts' | 'toefl'
  task_type: string
  scope: string
  raw_score_estimate: number | null
  section_band_estimate: number | null
  confidence: string
  metrics: { duration_ms: number; word_count: number; wpm: number | null }
  dimensions: { id: string; score?: number | null }[]
  strengths: { text: string; evidence: string }[]
  improvements: ReportImprovement[]
  citations: { id: string; title: string; source_url: string; rubric_version: string; score: number }[]
  unassessed_dimensions: string[]
  prompt_version: string
  rubric_version: string
  model_id: string
  model_version: string
  created_at: string
  transcript: string | null
  disclaimer: string
}

export type PracticeQuota = {
  analysis_used: number
  analysis_limit: number
  analysis_remaining: number
  realtime_used_ms: number
  realtime_limit_ms: number
  realtime_remaining_ms: number
}

export type PracticeReportListItem = PracticeReport & { mode: PracticeMode; retry_of_session_id: string | null }

export function fetchReports(cursor?: string) {
  const suffix = cursor ? `?cursor=${encodeURIComponent(cursor)}` : ''
  return api<{ reports: PracticeReportListItem[]; next_cursor: string | null }>(`/reports${suffix}`)
}

export function getPracticeQuota() {
  return api<PracticeQuota>('/me/quota')
}

export function createPracticeSession(questionId: string, mode: PracticeMode) {
  return api<PracticeSession>('/sessions', { method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() }, body: JSON.stringify({ question_id: questionId, mode }) })
}
export function getPracticeSession(sessionId: string) {
  return api<PracticeSession>(`/sessions/${sessionId}`)
}
export function cancelPracticeSession(sessionId: string, reason: 'exit' | 'refresh') {
  return api<{ id: string; status: 'cancelled' | 'interrupted'; mode: PracticeMode }>(`/sessions/${sessionId}/cancel`, { method: 'POST', body: JSON.stringify({ reason }) })
}
export function getReport(reportId: string) {
  return api<PracticeReport>(`/reports/${reportId}`)
}
export type UploadStage = 'grant' | 'uploading' | 'submitting'
export function submitResponse(responseId: string) {
  return api<{ session_id: string; status: string; job_id: string | null }>(`/responses/${responseId}/submit`, { method: 'POST', headers: { 'Idempotency-Key': responseId } })
}
export function submitTextResponse(responseId: string, text: string) {
  return api<{ session_id: string; status: string; job_id: string | null }>(`/responses/${responseId}/text`, { method: 'POST', body: JSON.stringify({ text }) })
}
export async function uploadAndSubmit(responseId: string, recording: Blob, onStage?: (stage: UploadStage) => void) {
  onStage?.('grant')
  const grant = await api<{ path: string; token: string }>(`/responses/${responseId}/upload-url`, { method: 'POST', body: JSON.stringify({ mime_type: recording.type }) })
  onStage?.('uploading')
  const { error } = await requireSupabase().storage.from('recordings').uploadToSignedUrl(grant.path, grant.token, recording, { contentType: recording.type.split(';')[0], upsert: false })
  if (error) throw error
  onStage?.('submitting')
  return submitResponse(responseId)
}
export function retryAnalysis(sessionId: string) {
  return api<{ session_id: string; status: string; job_id: string }>(`/sessions/${sessionId}/retry-analysis`, { method: 'POST' })
}
export function retryPractice(sessionId: string) {
  return api<{ id: string; retry_of_session_id: string; retry_focus_dimension: string | null; status: string }>(`/sessions/${sessionId}/retry`, { method: 'POST', headers: { 'Idempotency-Key': crypto.randomUUID() } })
}
export function deleteRecording(recordingId: string) {
  return api<void>(`/recordings/${recordingId}`, { method: 'DELETE' })
}
export function submitReportFeedback(reportId: string, rating: number, comment?: string) {
  return api<{ id: string; status: string }>(`/reports/${reportId}/feedback`, { method: 'POST', body: JSON.stringify({ rating, comment }) })
}
