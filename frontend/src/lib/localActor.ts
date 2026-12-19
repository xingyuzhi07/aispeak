export function normalizeActorEmail(email?: string | null): string {
  return String(email ?? '').trim().toLowerCase()
}
