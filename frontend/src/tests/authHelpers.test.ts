import { describe, expect, it } from 'vitest'
import {
  authErrorMessage,
  emailVerifiedFromError,
  isAccountExistsError,
  isAlreadyVerifiedError,
  isEmailNotConfirmedError,
  isInvalidCredentialsError,
  isRateLimitError,
  sanitizeRedirect,
} from '../lib/auth'

describe('auth error helpers', () => {
  it('recognizes account-exists responses from the backend and Supabase', () => {
    expect(isAccountExistsError(Object.assign(new Error('x'), { code: 'ACCOUNT_EXISTS' }))).toBe(true)
    expect(isAccountExistsError(new Error('User already registered'))).toBe(true)
    expect(isAccountExistsError(new Error('Invalid login credentials'))).toBe(false)
  })

  it('recognizes unconfirmed-email and invalid-credential errors', () => {
    expect(isEmailNotConfirmedError(new Error('Email not confirmed'))).toBe(true)
    expect(isEmailNotConfirmedError(new Error('Invalid login credentials'))).toBe(false)
    expect(isInvalidCredentialsError(new Error('Invalid login credentials'))).toBe(true)
    expect(isAlreadyVerifiedError(Object.assign(new Error('x'), { code: 'ALREADY_VERIFIED' }))).toBe(true)
  })

  it('maps rate limits differently for login, forgot and verification', () => {
    const error = Object.assign(new Error('too many requests'), { code: 'RATE_LIMITED' })
    expect(isRateLimitError(error)).toBe(true)
    expect(authErrorMessage(error, 'login')).toBe('请求过于频繁，请稍后重试。')
    expect(authErrorMessage(error, 'forgot')).toBe('请求过于频繁，请稍后重试。')
    expect(authErrorMessage(error, 'verify')).toBe('请求过于频繁，请稍后再试。')
    expect(authErrorMessage(error, 'reset')).toBe('请求过于频繁，请稍后再试。')
    const detailed = Object.assign(new Error('发送过于频繁，请 12 秒后再试。'), { code: 'RATE_LIMITED' })
    expect(authErrorMessage(detailed, 'verify')).toBe('发送过于频繁，请 12 秒后再试。')
    expect(authErrorMessage(detailed, 'reset')).toBe('发送过于频繁，请 12 秒后再试。')
    expect(authErrorMessage(detailed, 'login')).toBe('请求过于频繁，请稍后重试。')
  })

  it('maps backend verification, SMTP and network errors to readable Chinese', () => {
    expect(authErrorMessage(Object.assign(new Error('账号已经存在，请直接登录。'), { code: 'ACCOUNT_EXISTS' }), 'register')).toBe('账号已经存在，请直接登录。')
    expect(authErrorMessage(Object.assign(new Error('邮箱验证服务尚未配置，暂时无法发送验证码，请稍后重试。'), { code: 'EMAIL_NOT_CONFIGURED' }), 'register')).toContain('尚未配置')
    expect(authErrorMessage(Object.assign(new Error('验证码不正确，还可尝试 4 次。'), { code: 'VERIFICATION_INVALID' }), 'verify')).toBe('验证码不正确，还可尝试 4 次。')
    expect(authErrorMessage(new Error('请求超时，请检查网络后重试。'), 'login')).toBe('请求超时，请检查网络后重试。')
    expect(authErrorMessage(new Error('无法连接服务，请检查网络或稍后重试。'), 'login')).toBe('网络连接失败，请检查网络后重试。')
    expect(authErrorMessage(new Error('当前是离线单文件页面，无法连接注册/登录服务。请改用 http://localhost:5173 打开页面后重试。'), 'register')).toContain('离线单文件页面')
    expect(authErrorMessage(new Error('Invalid login credentials'), 'login')).toBe('邮箱或密码不正确，请重新输入。')
    expect(authErrorMessage(new Error('Email not confirmed'), 'login')).toBe('邮箱尚未验证，请先完成邮件验证。')
    expect(authErrorMessage(Object.assign(new Error('密码需为 6–72 个字节（约 24 个汉字以内），请调整后重试。'), { code: 'WEAK_PASSWORD' }), 'register')).toContain('72 个字节')
    expect(authErrorMessage(Object.assign(new Error('验证邮件发送失败，请稍后重试。'), { code: 'EMAIL_DELIVERY_FAILED' }), 'register')).toBe('验证邮件发送失败，请稍后重试。')
    expect(authErrorMessage(Object.assign(new Error('Request parameters or body failed validation'), { code: 'VALIDATION_ERROR' }), 'register')).toContain('6–72')
    expect(authErrorMessage(Object.assign(new Error('Request parameters or body failed validation'), { code: 'VALIDATION_ERROR' }), 'reset')).toContain('验证码和密码')
    expect(authErrorMessage(Object.assign(new Error('未找到该邮箱对应的账号，请先注册。'), { code: 'ACCOUNT_NOT_FOUND' }), 'reset')).toBe('未找到该邮箱对应的账号，请先注册。')
    expect(authErrorMessage(Object.assign(new Error('验证码不正确，还可尝试 4 次。'), { code: 'VERIFICATION_INVALID' }), 'reset')).toBe('验证码不正确，还可尝试 4 次。')
  })

  it('extracts account verification metadata and rejects malformed values', () => {
    expect(emailVerifiedFromError({ code: 'ACCOUNT_EXISTS', email_verified: true })).toBe(true)
    expect(emailVerifiedFromError({ code: 'ACCOUNT_EXISTS', email_verified: false })).toBe(false)
    expect(emailVerifiedFromError({ code: 'ACCOUNT_EXISTS' })).toBeNull()
    expect(emailVerifiedFromError(new Error('x'))).toBeNull()
    expect(emailVerifiedFromError(null)).toBeNull()
  })

  it('only allows safe internal redirects', () => {
    expect(sanitizeRedirect('/questions?exam=IELTS')).toBe('/questions?exam=IELTS')
    expect(sanitizeRedirect('/history')).toBe('/history')
    expect(sanitizeRedirect('https://evil.example')).toBe('/questions')
    expect(sanitizeRedirect('//evil.example')).toBe('/questions')
    expect(sanitizeRedirect('/login')).toBe('/questions')
    expect(sanitizeRedirect(undefined)).toBe('/questions')
  })
})
