import asyncio
import hashlib
import hmac
import html
import logging
import math
import re
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from typing import Any, Protocol
from uuid import UUID

from app.core.config import Settings
from app.core.problems import api_problem

logger = logging.getLogger(__name__)

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
CODE_PATTERN = re.compile(r"^\d{6}$")
PURPOSE_SIGNUP = "signup"
PURPOSE_RESET = "reset"
CODE_KINDS = {PURPOSE_SIGNUP, PURPOSE_RESET}


class EmailDeliveryError(Exception):
    """Raised when the verification email could not be delivered."""


class VerificationMailer(Protocol):
    async def send_code(self, *, email: str, code: str, ttl_seconds: int, kind: str = "signup") -> None: ...


def normalize_email(value: str) -> str:
    email = value.strip().lower()
    if not email or len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
        raise api_problem(422, "INVALID_EMAIL", "邮箱格式无效，请检查后重试。")
    return email


def generate_verification_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def code_pepper(settings: Settings) -> bytes:
    return hmac.new(settings.supabase_secret_key.encode("utf-8"), b"aispeak-email-code-v1", hashlib.sha256).digest()


def hash_verification_code(pepper: bytes, user_id: UUID | str, purpose: str, code: str) -> str:
    payload = f"{purpose}:{user_id}:{code}".encode("utf-8")
    return hmac.new(pepper, payload, hashlib.sha256).hexdigest()


def code_matches(pepper: bytes, user_id: UUID | str, purpose: str, code: str, expected_hash: str) -> bool:
    return hmac.compare_digest(hash_verification_code(pepper, user_id, purpose, code), expected_hash)


def _header_safe(value: str) -> str:
    return value.replace("\r", " ").replace("\n", " ").strip()


def build_verification_email(
    *, from_email: str, from_name: str, to_email: str, code: str, ttl_seconds: int, kind: str = PURPOSE_SIGNUP
) -> EmailMessage:
    if kind not in CODE_KINDS:
        raise ValueError("unsupported code kind")
    minutes = max(1, ttl_seconds // 60)
    safe_name = _header_safe(from_name) or "AISpeak 爱说"
    safe_from = _header_safe(from_email)
    safe_to = _header_safe(to_email)
    is_reset = kind == PURPOSE_RESET
    message = EmailMessage()
    message["Subject"] = f"【{safe_name}】{'重置密码验证码' if is_reset else '邮箱验证码'}"
    message["From"] = formataddr((safe_name, safe_from))
    message["To"] = safe_to
    message["Date"] = formatdate(localtime=True)
    domain = safe_from.rsplit("@", 1)[-1] or None
    message["Message-ID"] = make_msgid(domain=domain)
    action_text = "重置登录密码" if is_reset else "注册"
    warning_text = (
        "如果这不是你本人的操作，请忽略此邮件，你的密码不会被修改，也不要将验证码告诉他人。"
        if is_reset
        else "如果这不是你本人的操作，请忽略此邮件，也不要将验证码告诉他人。"
    )
    heading = "重置登录密码" if is_reset else "请完成邮箱验证"
    intro = (
        f"你正在重置 {safe_name} 账号的登录密码，请输入下面的 6 位重置验证码："
        if is_reset
        else f"你正在注册 {safe_name}，请输入下面的 6 位验证码："
    )
    text = (
        "你好，\n\n"
        f"你正在{action_text} {safe_name}。你的 6 位{'重置' if is_reset else '邮箱'}验证码是：\n\n"
        f"    {code}\n\n"
        f"验证码 {minutes} 分钟内有效，仅可使用一次。\n"
        f"{warning_text}\n\n"
        f"{safe_name}\n"
    )
    escaped_name = html.escape(safe_name)
    escaped_code = html.escape(code)
    body = f"""<!doctype html>
<html lang="zh-CN">
  <body style="margin:0;padding:24px;background:#fbf8f3;font-family:'Segoe UI','PingFang SC','Microsoft YaHei',sans-serif;color:#2a2622;">
    <div style="max-width:520px;margin:0 auto;padding:32px;border-radius:20px;background:#fffdf9;border:1px solid #e4ddd3;">
      <p style="margin:0 0 8px;font-size:13px;font-weight:700;letter-spacing:1.2px;color:#2c6b56;">{escaped_name}</p>
      <h1 style="margin:0 0 16px;font-size:24px;line-height:1.4;">{heading}</h1>
      <p style="margin:0 0 20px;font-size:15px;line-height:1.8;color:#5a534b;">{intro}</p>
      <div style="margin:0 0 20px;padding:18px 24px;border-radius:16px;background:#f1f7ef;border:1px solid #cfe1d1;text-align:center;font-size:34px;font-weight:750;letter-spacing:8px;color:#123f33;">{escaped_code}</div>
      <p style="margin:0 0 8px;font-size:13px;line-height:1.8;color:#5a534b;">验证码 {minutes} 分钟内有效，仅可使用一次。</p>
      <p style="margin:0;font-size:13px;line-height:1.8;color:#776f65;">{warning_text}</p>
    </div>
  </body>
</html>"""
    message.set_content(text)
    message.add_alternative(body, subtype="html")
    return message


class SmtpVerificationMailer:
    def __init__(self, settings: Settings, timeout_seconds: int = 15):
        if not settings.smtp_configured:
            raise EmailDeliveryError("SMTP is not configured")
        self.host = settings.smtp_host or ""
        self.port = settings.smtp_port
        self.username = settings.smtp_username or ""
        self.password = settings.smtp_password or ""
        self.from_email = settings.smtp_from_email or settings.smtp_username or ""
        self.from_name = settings.smtp_from_name
        self.use_ssl = settings.smtp_use_ssl
        self.use_starttls = settings.smtp_starttls
        self.timeout_seconds = timeout_seconds
        self.ssl_context = ssl.create_default_context()

    def _send_sync(self, message: EmailMessage) -> None:
        try:
            if self.use_ssl:
                client: smtplib.SMTP = smtplib.SMTP_SSL(
                    self.host, self.port, timeout=self.timeout_seconds, context=self.ssl_context
                )
            else:
                client = smtplib.SMTP(self.host, self.port, timeout=self.timeout_seconds)
            with client:
                client.ehlo()
                if not self.use_ssl and self.use_starttls:
                    client.starttls(context=self.ssl_context)
                    client.ehlo()
                client.login(self.username, self.password)
                client.send_message(message)
        except (smtplib.SMTPException, OSError) as exc:
            raise EmailDeliveryError(type(exc).__name__) from exc

    async def send_code(self, *, email: str, code: str, ttl_seconds: int, kind: str = PURPOSE_SIGNUP) -> None:
        message = build_verification_email(
            from_email=self.from_email,
            from_name=self.from_name,
            to_email=email,
            code=code,
            ttl_seconds=ttl_seconds,
            kind=kind,
        )
        await asyncio.to_thread(self._send_sync, message)


def build_mailer(settings: Settings) -> VerificationMailer | None:
    if not settings.smtp_configured:
        return None
    return SmtpVerificationMailer(settings)


def _utc(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


class EmailVerificationService:
    def __init__(self, *, db: Any, admin: Any, mailer: VerificationMailer | None, settings: Settings):
        self.db = db
        self.admin = admin
        self.mailer = mailer
        self.settings = settings
        self.pepper = code_pepper(settings)
        self.ttl_seconds = settings.email_code_ttl_seconds
        self.cooldown_seconds = settings.email_code_resend_cooldown_seconds
        self.max_attempts = settings.email_code_max_attempts
        self.hourly_limit = settings.email_code_hourly_limit

    async def _release_db(self) -> None:
        release = getattr(self.db, "release", None)
        if callable(release):
            await release()

    async def _acquire_db(self) -> None:
        acquire = getattr(self.db, "acquire", None)
        if callable(acquire):
            await acquire()

    async def _existing_user(self, email: str) -> dict[str, Any] | None:
        row = await self.db.fetchrow(
            "select id, email_confirmed_at from auth.users where lower(email)=$1 and deleted_at is null order by created_at asc limit 1",
            email,
        )
        return dict(row) if row else None

    def _create_user_sync(self, email: str, password: str, nickname: str | None) -> str:
        metadata = {"nickname": (nickname or "林同学").strip()[:40] or "林同学"}
        response = self.admin.auth.admin.create_user(
            {"email": email, "password": password, "email_confirm": False, "user_metadata": metadata}
        )
        user = getattr(response, "user", None)
        user_id = getattr(user, "id", None) or getattr(response, "id", None)
        if not user_id:
            raise RuntimeError("Supabase did not return a user id")
        return str(user_id)

    def _create_user_problem(self, exc: Exception):
        message = str(exc).lower()
        code = str(getattr(exc, "code", "") or "")
        status = getattr(exc, "status", None)
        if code in {"user_already_exists", "email_exists"} or "already been registered" in message or "already exists" in message:
            return api_problem(409, "ACCOUNT_EXISTS", "账号已经存在，请直接登录。")
        if code == "weak_password" or (status in (400, 422) and "password" in message):
            return api_problem(422, "WEAK_PASSWORD", "密码需为 6–72 个字节（约 24 个汉字以内），请调整后重试。")
        if status in (400, 422) and "email" in message:
            return api_problem(422, "INVALID_EMAIL", "邮箱格式无效，请检查后重试。")
        logger.warning("Supabase user creation failed: status=%s code=%s type=%s", status, code, type(exc).__name__)
        return api_problem(503, "REGISTRATION_UNAVAILABLE", "注册服务暂时不可用，请稍后重试。")

    def _delete_user_sync(self, user_id: str) -> None:
        self.admin.auth.admin.delete_user(user_id)

    def _confirm_user_sync(self, user_id: str) -> None:
        self.admin.auth.admin.update_user_by_id(user_id, {"email_confirm": True})

    def _reset_password_sync(self, user_id: str, new_password: str) -> None:
        self.admin.auth.admin.update_user_by_id(user_id, {"password": new_password, "email_confirm": True})

    async def _cleanup_failed_registration(self, user_id: str, code_row_id: int) -> None:
        try:
            await asyncio.to_thread(self._delete_user_sync, user_id)
        except Exception as exc:
            logger.warning("Failed to roll back unverified user: type=%s", type(exc).__name__)
            try:
                await self.db.execute(
                    "update public.email_verification_codes set consumed_at=now() where id=$1",
                    code_row_id,
                )
            except Exception as cleanup_exc:
                logger.warning("Failed to consume orphan verification code: type=%s", type(cleanup_exc).__name__)

    def _delivery_problem(self):
        return api_problem(503, "EMAIL_DELIVERY_FAILED", "验证邮件发送失败，请稍后重试。")

    def _require_mailer(self) -> VerificationMailer:
        if self.mailer is None:
            raise api_problem(503, "EMAIL_NOT_CONFIGURED", "邮箱验证服务尚未配置，请先在后端配置 SMTP 后再试。")
        return self.mailer

    async def register(self, *, email: str, password: str, nickname: str | None = None) -> dict:
        normalized = normalize_email(email)
        existing = await self._existing_user(normalized)
        if existing is not None:
            raise api_problem(
                409,
                "ACCOUNT_EXISTS",
                "账号已经存在，请直接登录。",
                extra={"email_verified": existing["email_confirmed_at"] is not None},
            )
        if len(password) < 6 or len(password.encode("utf-8")) > 72:
            raise api_problem(422, "WEAK_PASSWORD", "密码需为 6–72 个字节（约 24 个汉字以内），请调整后重试。")
        mailer = self._require_mailer()

        try:
            user_id = await asyncio.to_thread(self._create_user_sync, normalized, password, nickname)
        except Exception as exc:
            raise self._create_user_problem(exc) from None

        code = generate_verification_code()
        now = datetime.now(timezone.utc)
        expires_at = now + timedelta(seconds=self.ttl_seconds)
        code_hash = hash_verification_code(self.pepper, user_id, PURPOSE_SIGNUP, code)
        try:
            code_row_id = await self.db.fetchval(
                "insert into public.email_verification_codes (user_id,purpose,code_hash,expires_at) values ($1,$2,$3,$4) returning id",
                UUID(user_id),
                PURPOSE_SIGNUP,
                code_hash,
                expires_at,
            )
        except Exception as exc:
            logger.warning("Failed to store verification code: type=%s", type(exc).__name__)
            await self._cleanup_failed_registration(user_id, -1)
            raise api_problem(503, "REGISTRATION_UNAVAILABLE", "注册服务暂时不可用，请稍后重试。") from None

        await self._release_db()
        try:
            await mailer.send_code(email=normalized, code=code, ttl_seconds=self.ttl_seconds, kind=PURPOSE_SIGNUP)
        except Exception as exc:
            logger.warning("Verification email delivery failed: type=%s", type(exc).__name__)
            await self._acquire_db()
            await self._cleanup_failed_registration(user_id, code_row_id)
            raise self._delivery_problem() from None

        return {
            "status": "verification_sent",
            "email": normalized,
            "expires_in_seconds": self.ttl_seconds,
            "resend_cooldown_seconds": self.cooldown_seconds,
        }

    async def _issue_code(self, *, user_id: UUID, email: str, purpose: str, kind: str) -> None:
        mailer = self._require_mailer()
        code = generate_verification_code()
        code_hash = hash_verification_code(self.pepper, user_id, purpose, code)

        # Serialize code issuance per user and purpose so concurrent requests cannot bypass cooldown.
        async with self.db.transaction():
            await self.db.execute("select pg_advisory_xact_lock(hashtext($1))", f"{purpose}:{user_id}")
            now = datetime.now(timezone.utc)
            latest = await self.db.fetchrow(
                "select created_at from public.email_verification_codes where user_id=$1 and purpose=$2 order by created_at desc, id desc limit 1",
                user_id,
                purpose,
            )
            if latest is not None:
                elapsed = (now - _utc(latest["created_at"])).total_seconds()
                if elapsed < self.cooldown_seconds:
                    remaining = max(1, math.ceil(self.cooldown_seconds - elapsed))
                    raise api_problem(429, "RATE_LIMITED", f"发送过于频繁，请 {remaining} 秒后再试。")

            hourly_count = await self.db.fetchval(
                "select count(*) from public.email_verification_codes where user_id=$1 and purpose=$2 and created_at > $3",
                user_id,
                purpose,
                now - timedelta(hours=1),
            )
            if int(hourly_count or 0) >= self.hourly_limit:
                raise api_problem(429, "RATE_LIMITED", "验证码发送次数过多，请稍后再试。")

            expires_at = now + timedelta(seconds=self.ttl_seconds)
            code_row_id = await self.db.fetchval(
                "insert into public.email_verification_codes (user_id,purpose,code_hash,expires_at) values ($1,$2,$3,$4) returning id",
                user_id,
                purpose,
                code_hash,
                expires_at,
            )

        await self._release_db()
        try:
            await mailer.send_code(email=email, code=code, ttl_seconds=self.ttl_seconds, kind=kind)
        except Exception as exc:
            logger.warning("Verification email delivery failed: type=%s", type(exc).__name__)
            await self._acquire_db()
            try:
                await self.db.execute("delete from public.email_verification_codes where id=$1", code_row_id)
            except Exception as cleanup_exc:
                logger.warning("Failed to remove unsent verification code: type=%s", type(cleanup_exc).__name__)
            raise self._delivery_problem() from None

        await self._acquire_db()
        await self.db.execute(
            "update public.email_verification_codes set consumed_at=now() where user_id=$1 and purpose=$2 and consumed_at is null and id<>$3",
            user_id,
            purpose,
            code_row_id,
        )

    async def resend(self, *, email: str) -> dict:
        normalized = normalize_email(email)
        user = await self._existing_user(normalized)
        if user is None:
            raise api_problem(404, "ACCOUNT_NOT_FOUND", "未找到该邮箱对应的账号，请先注册。")
        if user["email_confirmed_at"] is not None:
            raise api_problem(409, "ALREADY_VERIFIED", "邮箱已完成验证，请直接登录。")
        await self._issue_code(
            user_id=UUID(str(user["id"])),
            email=normalized,
            purpose=PURPOSE_SIGNUP,
            kind=PURPOSE_SIGNUP,
        )
        return {"status": "sent", "resend_cooldown_seconds": self.cooldown_seconds}

    async def request_password_reset(self, *, email: str) -> dict:
        normalized = normalize_email(email)
        user = await self._existing_user(normalized)
        if user is None:
            raise api_problem(404, "ACCOUNT_NOT_FOUND", "未找到该邮箱对应的账号，请先注册。")
        await self._issue_code(
            user_id=UUID(str(user["id"])),
            email=normalized,
            purpose=PURPOSE_RESET,
            kind=PURPOSE_RESET,
        )
        return {
            "status": "sent",
            "email": normalized,
            "email_verified": user["email_confirmed_at"] is not None,
            "expires_in_seconds": self.ttl_seconds,
            "resend_cooldown_seconds": self.cooldown_seconds,
        }

    async def _consume_all_codes(self, user_id: UUID, purpose: str) -> None:
        await self.db.execute(
            "update public.email_verification_codes set consumed_at=now() where user_id=$1 and purpose=$2 and consumed_at is null",
            user_id,
            purpose,
        )

    async def _match_active_code(self, user_id: UUID, purpose: str, clean_code: str) -> None:
        rows = await self.db.fetch(
            "select id,code_hash,attempts,expires_at from public.email_verification_codes where user_id=$1 and purpose=$2 and consumed_at is null order by created_at desc, id desc limit $3",
            user_id,
            purpose,
            self.hourly_limit,
        )
        if not rows:
            raise api_problem(400, "VERIFICATION_INVALID", "验证码不正确或已过期，请重新发送验证码。")
        now = datetime.now(timezone.utc)
        active = [row for row in rows if _utc(row["expires_at"]) > now]
        if not active:
            await self._consume_all_codes(user_id, purpose)
            raise api_problem(400, "VERIFICATION_EXPIRED", "验证码已过期，请重新发送验证码。")

        # Match any still-active code so an older valid email or an in-flight resend is not rejected.
        matched = next(
            (row for row in active if code_matches(self.pepper, user_id, purpose, clean_code, row["code_hash"])),
            None,
        )
        if matched is not None:
            return
        candidates = [row for row in active if int(row["attempts"]) < self.max_attempts]
        if not candidates:
            await self._consume_all_codes(user_id, purpose)
            raise api_problem(400, "VERIFICATION_TOO_MANY_ATTEMPTS", "验证码错误次数过多，请重新发送验证码。")
        target = candidates[0]
        # Atomic increment prevents concurrent wrong guesses from bypassing the attempt cap.
        updated = await self.db.fetchrow(
            "update public.email_verification_codes set attempts=attempts+1, consumed_at=case when attempts+1 >= $2 then now() else consumed_at end where id=$1 and consumed_at is null and attempts < $2 returning attempts, consumed_at",
            target["id"],
            self.max_attempts,
        )
        if updated is None or updated["consumed_at"] is not None or int(updated["attempts"]) >= self.max_attempts:
            await self._consume_all_codes(user_id, purpose)
            raise api_problem(400, "VERIFICATION_TOO_MANY_ATTEMPTS", "验证码错误次数过多，请重新发送验证码。")
        remaining = self.max_attempts - int(updated["attempts"])
        raise api_problem(400, "VERIFICATION_INVALID", f"验证码不正确，还可尝试 {remaining} 次。")

    async def verify(self, *, email: str, code: str) -> dict:
        normalized = normalize_email(email)
        clean_code = code.strip()
        if not CODE_PATTERN.fullmatch(clean_code):
            raise api_problem(400, "VERIFICATION_INVALID", "请输入邮件中的 6 位数字验证码。")

        user = await self._existing_user(normalized)
        if user is None:
            raise api_problem(400, "VERIFICATION_INVALID", "验证码不正确或已过期，请重新发送验证码。")
        user_id = UUID(str(user["id"]))
        if user["email_confirmed_at"] is not None:
            return {"status": "verified", "email": normalized}

        await self._match_active_code(user_id, PURPOSE_SIGNUP, clean_code)
        try:
            await asyncio.to_thread(self._confirm_user_sync, str(user_id))
        except Exception as exc:
            logger.warning("Supabase email confirmation failed: type=%s", type(exc).__name__)
            raise api_problem(503, "VERIFICATION_UNAVAILABLE", "暂时无法完成邮箱验证，请稍后重试。") from None

        await self._consume_all_codes(user_id, PURPOSE_SIGNUP)
        return {"status": "verified", "email": normalized}

    async def reset_password(self, *, email: str, code: str, new_password: str) -> dict:
        normalized = normalize_email(email)
        clean_code = code.strip()
        if not CODE_PATTERN.fullmatch(clean_code):
            raise api_problem(400, "VERIFICATION_INVALID", "请输入邮件中的 6 位数字验证码。")
        if len(new_password) < 6 or len(new_password.encode("utf-8")) > 72:
            raise api_problem(422, "WEAK_PASSWORD", "密码需为 6–72 个字节（约 24 个汉字以内），请调整后重试。")

        user = await self._existing_user(normalized)
        if user is None:
            raise api_problem(404, "ACCOUNT_NOT_FOUND", "未找到该邮箱对应的账号，请先注册。")
        user_id = UUID(str(user["id"]))
        await self._match_active_code(user_id, PURPOSE_RESET, clean_code)

        try:
            await asyncio.to_thread(self._reset_password_sync, str(user_id), new_password)
        except Exception as exc:
            logger.warning("Supabase password reset failed: type=%s", type(exc).__name__)
            raise api_problem(503, "VERIFICATION_UNAVAILABLE", "暂时无法重置密码，请稍后重试。") from None

        await self._consume_all_codes(user_id, PURPOSE_RESET)
        await self._consume_all_codes(user_id, PURPOSE_SIGNUP)
        return {"status": "reset", "email": normalized}
