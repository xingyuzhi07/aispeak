import { api } from './client'
import type { PracticeMode, Question } from '../types'

type RemoteItem = { seq: number; prompt_text: string; prep_seconds: number; speak_seconds: number }
type RemoteQuestion = {
  id: string
  exam: 'ielts' | 'toefl'
  task_type: string
  title: string
  topic: string
  difficulty: number
  instructions: { allowed_modes: PracticeMode[]; description?: string }
  scoring_points: string[]
  items: RemoteItem[]
}
type QuestionResponse = { questions: RemoteQuestion[]; next_cursor: string | null }

const taskNames: Record<string, string> = {
  ielts_part_1: 'Part 1', ielts_part_2: 'Part 2', ielts_part_3: 'Part 3',
  listen_and_repeat: 'Listen and Repeat', take_an_interview: 'Take an Interview',
}

function mapQuestion(item: RemoteQuestion): Question {
  const first = item.items[0]
  const totalSeconds = item.items.reduce((total, current) => total + current.prep_seconds + current.speak_seconds, 0)
  return {
    id: item.id,
    exam: item.exam.toUpperCase() as Question['exam'],
    task: taskNames[item.task_type] ?? item.task_type,
    topic: item.topic,
    title: item.title,
    titleZh: item.topic,
    description: item.instructions.description ?? first?.prompt_text ?? item.title,
    duration: totalSeconds >= 60 ? `约 ${Math.max(1, Math.round(totalSeconds / 60))} 分钟` : `${totalSeconds} 秒`,
    difficulty: item.difficulty <= 1 ? '基础' : item.difficulty === 2 ? '进阶' : '挑战',
    modes: item.instructions.allowed_modes,
    items: item.items.length,
    prepSeconds: first?.prep_seconds ?? 0,
    responseSeconds: first?.speak_seconds ?? 45,
    cue: item.scoring_points,
  }
}

export async function fetchQuestions(cursor?: string): Promise<QuestionResponse> {
  const suffix = cursor ? `?cursor=${encodeURIComponent(cursor)}` : ''
  return api<QuestionResponse>(`/questions${suffix}`)
}

export async function fetchAllQuestions(): Promise<Question[]> {
  const unique = new Map<string, Question>()
  let cursor: string | undefined
  do {
    const page = await fetchQuestions(cursor)
    page.questions.map(mapQuestion).forEach((question) => unique.set(question.id, question))
    cursor = page.next_cursor ?? undefined
  } while (cursor)
  return [...unique.values()]
}
