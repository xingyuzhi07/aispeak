export type Exam = 'IELTS' | 'TOEFL'
export type PracticeMode = 'strict' | 'guided' | 'free_chat'

export type AvatarValue =
  | { kind: 'preset'; presetId: string }
  | { kind: 'custom'; dataUrl: string }

export interface Question {
  id: string
  exam: Exam
  task: string
  topic: string
  title: string
  titleZh: string
  description: string
  duration: string
  difficulty: '基础' | '进阶' | '挑战'
  modes: PracticeMode[]
  items: number
  prepSeconds: number
  responseSeconds: number
  cue: string[]
}

export interface Improvement {
  dimension: string
  priority: number
  evidence: string
  issue: string
  suggestion: string
  rewrite: string
  nextDrill: string
  citation: string
}

export interface HistoryItem {
  id: string
  exam: Exam
  task: string
  title: string
  date: string
  time: string
  mode: PracticeMode
  duration: string
  wpm: number
  focus: string
  score: string
  status: '已完成' | '分析中'
  retry?: boolean
  reportId?: string
  sessionId?: string
  recordingDeleted?: boolean
}

export type FavoriteType = 'question' | 'report' | 'expression' | (string & {})

export interface FavoriteItem {
  id: string
  type: FavoriteType
  targetId: string
  title: string
  subtitle: string
  exam?: Exam
  route: string
  createdAt: number
}

export type FeedbackType = 'system_error' | 'suggestion' | 'other'

export interface UserFeedback {
  id: string
  type: FeedbackType
  description: string
  contact?: string
  path: string
  createdAt: number
  status: '已记录 · 演示'
}
