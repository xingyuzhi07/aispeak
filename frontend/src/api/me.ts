import { api } from './client'

export function deleteAccount() {
  return api<{ status: string; audit_id: number }>('/me', {
    method: 'DELETE',
    body: JSON.stringify({ confirmation: 'DELETE_MY_ACCOUNT' }),
  })
}
