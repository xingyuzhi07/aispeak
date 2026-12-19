import { describe, expect, it, vi } from 'vitest'
import { api } from '../api/client'
import { deleteAccount } from '../api/me'

vi.mock('../api/client', () => ({ api: vi.fn() }))

describe('account API', () => {
  it('sends the explicit DELETE_MY_ACCOUNT confirmation to DELETE /me', async () => {
    vi.mocked(api).mockResolvedValue({ status: 'deleted', audit_id: 7 })
    await deleteAccount()
    expect(vi.mocked(api)).toHaveBeenCalledWith('/me', {
      method: 'DELETE',
      body: JSON.stringify({ confirmation: 'DELETE_MY_ACCOUNT' }),
    })
  })
})
