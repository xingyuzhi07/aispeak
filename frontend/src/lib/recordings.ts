export interface SessionResponseLike {
  id: string
  seq?: number
  recording_id: string | null
  recording_status: string | null
}

export interface DeleteRecordingsResult {
  total: number
  deleted: string[]
  failed: { id: string; message: string }[]
}

export function activeRecordingIds(responses: SessionResponseLike[]): string[] {
  const seen = new Set<string>()
  const ids: string[] = []
  responses.forEach((response) => {
    if (!response.recording_id) return
    if (response.recording_status === 'deleted') return
    if (seen.has(response.recording_id)) return
    seen.add(response.recording_id)
    ids.push(response.recording_id)
  })
  return ids
}

export function deletedRecordingCount(responses: SessionResponseLike[]): number {
  return responses.filter((response) => Boolean(response.recording_id) && response.recording_status === 'deleted').length
}

export async function deleteSessionRecordings(
  responses: SessionResponseLike[],
  remove: (recordingId: string) => Promise<void>,
): Promise<DeleteRecordingsResult> {
  const ids = activeRecordingIds(responses)
  const result: DeleteRecordingsResult = { total: ids.length, deleted: [], failed: [] }
  for (const id of ids) {
    try {
      await remove(id)
      result.deleted.push(id)
    } catch (error) {
      const status = (error as { status?: number } | null)?.status
      if (status === 404) {
        // Already deleted elsewhere: the desired state is reached.
        result.deleted.push(id)
        continue
      }
      const message = error instanceof Error && error.message ? error.message : '删除失败，请重试'
      result.failed.push({ id, message })
    }
  }
  return result
}
