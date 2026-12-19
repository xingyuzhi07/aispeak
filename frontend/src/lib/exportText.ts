import type { PracticeReport } from '../api/practice'

const taskNames: Record<string, string> = {
  ielts_part_1: 'Part 1',
  ielts_part_2: 'Part 2',
  ielts_part_3: 'Part 3',
  listen_and_repeat: 'Listen and Repeat',
  take_an_interview: 'Take an Interview',
}

function formatDuration(milliseconds: number) {
  const seconds = Math.max(0, Math.round(milliseconds / 1000))
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, '0')}`
}

export function buildPracticeExportText(reports: PracticeReport[], exportedAt = new Date()): string {
  const lines: string[] = [
    'AISpeak爱说 · 练习文本导出',
    `导出时间：${exportedAt.toLocaleString('zh-CN', { hour12: false })}`,
    `报告数量：${reports.length}`,
    '',
  ]
  if (!reports.length) {
    lines.push('暂无真实练习报告。')
    return lines.join('\n')
  }
  reports.forEach((report, index) => {
    const created = new Date(report.created_at)
    lines.push(
      `${index + 1}. ${report.title}`,
      `考试与题型：${report.exam.toUpperCase()} · ${taskNames[report.task_type] ?? report.task_type}`,
      `生成时间：${Number.isNaN(created.getTime()) ? '时间未知' : created.toLocaleString('zh-CN', { hour12: false })}`,
      `作答时长：${formatDuration(report.metrics?.duration_ms ?? 0)} · 有效词数：${report.metrics?.word_count ?? 0} · WPM：${report.metrics?.wpm ?? '—'}`,
      `本题练习估计：${report.raw_score_estimate ?? '未输出（需完整维度或练习估计不可用）'}`,
      `版本：${report.schema_version} · ${report.prompt_version} · ${report.rubric_version} · ${report.model_version}`,
      '',
      '【亮点】',
    )
    if (report.strengths?.length) {
      report.strengths.forEach((item) => lines.push(`- ${item.text}`, `  原话证据：${item.evidence}`))
    } else {
      lines.push('本次报告未提供亮点反馈。')
    }
    lines.push('', '【优先改进】')
    if (report.improvements?.length) {
      report.improvements.forEach((item, itemIndex) => {
        lines.push(
          `${itemIndex + 1}) [${item.dimension} · 优先级 ${item.priority}] ${item.issue}`,
          `   原话证据：${item.evidence}`,
          `   修改建议：${item.suggestion}`,
          `   保持原意的改写：${item.rewrite}`,
          `   下一步练习：${item.next_drill}`,
          `   引用编号：${item.citation_ids?.length ? item.citation_ids.join(', ') : '本次无外部引用'}`,
        )
      })
    } else {
      lines.push('本次报告没有优先改进项。')
    }
    lines.push('', '【教学依据】')
    if (report.citations?.length) {
      report.citations.forEach((citation) => lines.push(`- #${citation.id.slice(0, 8)} ${citation.title}（${citation.source_url} · ${citation.rubric_version}）`))
    } else {
      lines.push('本次报告没有外部教学引用。')
    }
    if (report.unassessed_dimensions?.length) {
      lines.push('', `【未评估维度】${report.unassessed_dimensions.join('、')}（没有经授权的声学评估依据，不从文本推断）`)
    }
    lines.push('', '【原始转写】', report.transcript || '（本次报告未包含转写文本）', '', 'AI 练习反馈，非官方成绩。', '', '---', '')
  })
  return lines.join('\n').trimEnd()
}
