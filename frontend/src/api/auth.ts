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

export interface RequestPasswordResetResponse {
  status: 'sent'
  email: string
  email_verified: boolean
  expires_in_seconds: number
  resend_cooldown_seconds: number
}

export interface ConfirmPasswordResetResponse {
  status: 'reset'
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

export function requestPasswordResetCode(email: string) {
  return publicApi<RequestPasswordResetResponse>('/auth/password-reset/request', {
    method: 'POST',
    body: JSON.stringify({ email }),
  })
}

export function resetPasswordWithCode(email: string, code: string, newPassword: string) {
  return publicApi<ConfirmPasswordResetResponse>('/auth/password-reset/confirm', {
    method: 'POST',
    body: JSON.stringify({ email, code, new_password: newPassword }),
  })
}
