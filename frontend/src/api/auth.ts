import { publicApi } from './client'

export interface RegisterAccountResponse {
  status: 'verification_sent'
  email: string
  expires_in_seconds: number
  resend_cooldown_seconds: number
}

export interface ResendVerificationResponse {
  status: 'sent'
  resend_cooldown_seconds: number
}

export interface VerifyEmailResponse {
  status: 'verified'
  email: string
}

export function registerAccount(payload: { email: string; password: string; nickname?: string }) {
  return publicApi<RegisterAccountResponse>('/auth/register', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function resendVerificationCode(email: string) {
  return publicApi<ResendVerificationResponse>('/auth/resend-verification', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })
}

export function verifyEmailCode(email: string, code: string) {
  return publicApi<VerifyEmailResponse>('/auth/verify-email', {
    method: 'POST',
    body: JSON.stringify({ email, code }),
  })
}
