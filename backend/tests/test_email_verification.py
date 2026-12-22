from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import smtplib
import ssl
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.api.v1 import auth as auth_api
from app.core.config import Settings
from app.main import app
from app.services import email_verification as email_module
from app.services.email_verification import (
    PURPOSE_RESET,
    PURPOSE_SIGNUP,
    EmailDeliveryError,
    EmailVerificationService,
    SmtpVerificationMailer,
    build_mailer,
    build_verification_email,
    code_matches,
    code_pepper,
    generate_verification_code,
    hash_verification_code,
    normalize_email,
)


def make_settings(**overrides) -> Settings:
    values = {
        "supabase_url": "https://example.supabase.co",
        "supabase_publishable_key": "public-key",
        "supabase_secret_key": "secret-key",
        "database_url": "postgresql://example",
        "moss_api_key": "moss-key",
        "deepseek_api_key": "deepseek-key",
        "embedding_api_key": "embedding-key",
        "embedding_base_url": "https://embedding.example",
    }
    values.update(overrides)
    return Settings(**values)


class FakeDb:
    def __init__(self, users: dict[str, dict] | None = None):
        self.users = users or {}
        self.codes: list[dict] = []
        self.next_id = 1
        self.fail_insert = False

    @asynccontextmanager
    async def transaction(self):
        yield

    async def fetch(self, query: str, *args):
        if "select id,code_hash,attempts,expires_at from public.email_verification_codes" in query:
            rows = [row for row in self.codes if row["user_id"] == args[0] and row["purpose"] == args[1] and row["consumed_at"] is None]
            rows.sort(key=lambda row: (row["created_at"], row["id"]), reverse=True)
            limit = int(args[2]) if len(args) > 2 else len(rows)
            return [dict(row) for row in rows[:limit]]
        raise AssertionError(f"Unexpected fetch query: {query}")

    async def fetchrow(self, query: str, *args):
        if "from auth.users" in query:
            user = self.users.get(args[0])
            return dict(user) if user else None
        if "select created_at from public.email_verification_codes" in query:
            rows = [row for row in self.codes if row["user_id"] == args[0] and row["purpose"] == args[1]]
            if not rows:
                return None
            return dict(max(rows, key=lambda row: (row["created_at"], row["id"])))
        if "set attempts=attempts+1" in query:
            row_id, max_attempts = args[0], int(args[1])
            for row in self.codes:
                if row["id"] == row_id and row["consumed_at"] is None and row["attempts"] < max_attempts:
                    row["attempts"] += 1
                    if row["attempts"] >= max_attempts:
                        row["consumed_at"] = datetime.now(timezone.utc)
                    return {"attempts": row["attempts"], "consumed_at": row["consumed_at"]}
            return None
        raise AssertionError(f"Unexpected fetchrow query: {query}")

    async def fetchval(self, query: str, *args):
        if "insert into public.email_verification_codes" in query:
            if self.fail_insert:
                raise RuntimeError("db unavailable")
            row = {
                "id": self.next_id,
                "user_id": args[0],
                "purpose": args[1],
                "code_hash": args[2],
                "expires_at": args[3],
                "attempts": 0,
                "consumed_at": None,
                "created_at": datetime.now(timezone.utc),
            }
            self.next_id += 1
            self.codes.append(row)
            return row["id"]
        if "select count(*)" in query:
            return sum(
                1
                for row in self.codes
                if row["user_id"] == args[0] and row["purpose"] == args[1] and row["created_at"] > args[2]
            )
        raise AssertionError(f"Unexpected fetchval query: {query}")

    async def execute(self, query: str, *args):
        if "pg_advisory_xact_lock" in query:
            return "SELECT 1"
        if "set consumed_at=now() where id=$1" in query:
            for row in self.codes:
                if row["id"] == args[0]:
                    row["consumed_at"] = datetime.now(timezone.utc)
            return "UPDATE 1"
        if "set attempts=$2, consumed_at=now() where id=$1" in query:
            for row in self.codes:
                if row["id"] == args[0]:
                    row["attempts"] = args[1]
                    row["consumed_at"] = datetime.now(timezone.utc)
            return "UPDATE 1"
        if "set attempts=$2 where id=$1" in query:
            for row in self.codes:
                if row["id"] == args[0]:
                    row["attempts"] = args[1]
            return "UPDATE 1"
        if "set consumed_at=now() where user_id=$1 and purpose=$2 and consumed_at is null and id<>$3" in query:
            for row in self.codes:
                if row["user_id"] == args[0] and row["purpose"] == args[1] and row["consumed_at"] is None and row["id"] != args[2]:
                    row["consumed_at"] = datetime.now(timezone.utc)
            return "UPDATE"
        if "set consumed_at=now() where user_id=$1 and purpose=$2 and consumed_at is null" in query:
            for row in self.codes:
                if row["user_id"] == args[0] and row["purpose"] == args[1] and row["consumed_at"] is None:
                    row["consumed_at"] = datetime.now(timezone.utc)
            return "UPDATE"
        if "delete from public.email_verification_codes where id=$1" in query:
            self.codes = [row for row in self.codes if row["id"] != args[0]]
            return "DELETE 1"
        raise AssertionError(f"Unexpected execute query: {query}")

    async def close(self) -> None:
        return None


class FakeAuthError(Exception):
    def __init__(self, message: str, status: int = 422, code: str = "user_already_exists"):
        super().__init__(message)
        self.status = status
        self.code = code


class FakeAdminApi:
    def __init__(self, db: FakeDb):
        self.db = db
        self.created: list[dict] = []
        self.confirmed: list[str] = []
        self.confirm_calls: list[tuple[str, dict]] = []
        self.update_calls: list[tuple[str, dict]] = []
        self.deleted: list[str] = []
        self.create_error: Exception | None = None
        self.confirm_error: Exception | None = None
        self.delete_error: Exception | None = None

    def create_user(self, attributes: dict):
        if self.create_error:
            raise self.create_error
        self.created.append(attributes)
        user_id = str(uuid4())
        self.db.users[attributes["email"]] = {"id": UUID(user_id), "email_confirmed_at": None}
        return SimpleNamespace(user=SimpleNamespace(id=user_id))

    def update_user_by_id(self, user_id: str, attributes: dict):
        if self.confirm_error:
            raise self.confirm_error
        self.update_calls.append((user_id, dict(attributes)))
        if attributes.get("email_confirm"):
            self.confirmed.append(user_id)
            self.confirm_calls.append((user_id, dict(attributes)))
            for user in self.db.users.values():
                if str(user["id"]) == user_id:
                    user["email_confirmed_at"] = datetime.now(timezone.utc)
        return SimpleNamespace(user=SimpleNamespace(id=user_id))

    def delete_user(self, user_id: str):
        if self.delete_error:
            raise self.delete_error
        self.deleted.append(user_id)
        self.db.users = {email: user for email, user in self.db.users.items() if str(user["id"]) != user_id}


class FakeAdmin:
    def __init__(self, db: FakeDb):
        self.admin = FakeAdminApi(db)
        self.auth = SimpleNamespace(admin=self.admin)


class FakeMailer:
    def __init__(self):
        self.sent: list[dict] = []
        self.error: Exception | None = None

    async def send_code(self, *, email: str, code: str, ttl_seconds: int, kind: str = "signup") -> None:
        if self.error:
            raise self.error
        self.sent.append({"email": email, "code": code, "ttl_seconds": ttl_seconds, "kind": kind})


class FakeSmtpClient:
    instances: list["FakeSmtpClient"] = []

    def __init__(self, host: str, port: int, timeout: int | None = None, context=None):
        self.host = host
        self.port = port
        self.timeout = timeout
        self.context = context
        self.calls: list = []
        type(self).instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def ehlo(self):
        self.calls.append("ehlo")

    def starttls(self, context=None):
        self.calls.append(("starttls", context))

    def login(self, username: str, password: str):
        self.calls.append(("login", username, password))

    def send_message(self, message):
        self.calls.append(("send", message["Subject"]))


class FailingSmtpClient(FakeSmtpClient):
    def login(self, username: str, password: str):
        raise smtplib.SMTPAuthenticationError(535, b"authentication failed")


class FakeRedis:
    def __init__(self):
        self.values: dict[str, int] = {}

    async def incr(self, key: str) -> int:
        self.values[key] = self.values.get(key, 0) + 1
        return self.values[key]

    async def expire(self, key: str, seconds: int) -> bool:
        return True


class FakeRequest:
    def __init__(self, host: str, *, redis=None, headers: dict[str, str] | None = None):
        self.client = SimpleNamespace(host=host)
        self.headers = headers or {}
        self.app = SimpleNamespace(state=SimpleNamespace(redis=redis))


def override_auth_dependencies(db: FakeDb, admin: FakeAdmin, mailer: FakeMailer | None) -> None:
    app.dependency_overrides[auth_api.get_auth_db] = lambda: db
    app.dependency_overrides[auth_api.get_auth_admin] = lambda: admin
    app.dependency_overrides[auth_api.get_verification_mailer] = lambda: mailer
    app.dependency_overrides[auth_api.register_rate_limit] = lambda: None
    app.dependency_overrides[auth_api.resend_rate_limit] = lambda: None
    app.dependency_overrides[auth_api.verify_rate_limit] = lambda: None
    app.dependency_overrides[auth_api.reset_request_rate_limit] = lambda: None
    app.dependency_overrides[auth_api.reset_confirm_rate_limit] = lambda: None


def clear_auth_dependencies() -> None:
    for dependency in (
        auth_api.get_auth_db,
        auth_api.get_auth_admin,
        auth_api.get_verification_mailer,
        auth_api.register_rate_limit,
        auth_api.resend_rate_limit,
        auth_api.verify_rate_limit,
        auth_api.reset_request_rate_limit,
        auth_api.reset_confirm_rate_limit,
    ):
        app.dependency_overrides.pop(dependency, None)


def make_service(db: FakeDb, admin: FakeAdmin, mailer: FakeMailer | None, settings: Settings | None = None):
    return EmailVerificationService(db=db, admin=admin, mailer=mailer, settings=settings or make_settings())


def test_generated_code_is_six_digits_and_hash_is_bound_to_user_and_purpose() -> None:
    code = generate_verification_code()
    assert len(code) == 6 and code.isdigit()
    settings = make_settings()
    pepper = code_pepper(settings)
    user_id = uuid4()
    digest = hash_verification_code(pepper, user_id, PURPOSE_SIGNUP, code)
    assert digest != code
    assert code_matches(pepper, user_id, PURPOSE_SIGNUP, code, digest)
    assert not code_matches(pepper, user_id, PURPOSE_SIGNUP, "000000" if code != "000000" else "111111", digest)
    assert not code_matches(pepper, uuid4(), PURPOSE_SIGNUP, code, digest)
    assert not code_matches(pepper, user_id, "reset", code, digest)


def test_normalize_email_trims_and_rejects_invalid_values() -> None:
    assert normalize_email("  Student@Example.COM ") == "student@example.com"
    with pytest.raises(HTTPException) as error:
        normalize_email("not-an-email")
    assert getattr(error.value, "code", None) == "INVALID_EMAIL"


def test_build_verification_email_contains_code_and_safe_headers() -> None:
    message = build_verification_email(
        from_email="noreply@example.com",
        from_name="AISpeak 爱说\r\nBcc: evil@example.com",
        to_email="student@example.com",
        code="123456",
        ttl_seconds=600,
    )
    assert "123456" in message.get_body(preferencelist=("plain",)).get_content()
    assert "10 分钟" in message.get_body(preferencelist=("plain",)).get_content()
    assert "123456" in message.get_body(preferencelist=("html",)).get_content()
    assert message["To"] == "student@example.com"
    assert "\r" not in message["From"] and "\n" not in message["From"]
    assert "evil@example.com" in message["From"]


@pytest.mark.asyncio
async def test_register_creates_unconfirmed_user_stores_hash_and_sends_code() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    result = await service.register(email=" Student@Example.com ", password="secret123", nickname="小爱")
    assert result["status"] == "verification_sent"
    assert result["email"] == "student@example.com"
    assert result["expires_in_seconds"] == 600
    assert result["resend_cooldown_seconds"] == 60
    assert len(admin.admin.created) == 1
    assert admin.admin.created[0]["email"] == "student@example.com"
    assert admin.admin.created[0]["email_confirm"] is False
    assert admin.admin.created[0]["user_metadata"]["nickname"] == "小爱"
    assert len(mailer.sent) == 1
    assert len(mailer.sent[0]["code"]) == 6
    assert len(db.codes) == 1
    assert db.codes[0]["code_hash"] != mailer.sent[0]["code"]
    assert code_matches(
        code_pepper(make_settings()),
        db.codes[0]["user_id"],
        PURPOSE_SIGNUP,
        mailer.sent[0]["code"],
        db.codes[0]["code_hash"],
    )


@pytest.mark.asyncio
async def test_register_rejects_existing_account_before_requiring_mailer() -> None:
    user_id = uuid4()
    db = FakeDb({"student@example.com": {"id": user_id, "email_confirmed_at": datetime.now(timezone.utc)}})
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer, settings=make_settings(smtp_host=None, smtp_username=None, smtp_password=None))
    with pytest.raises(HTTPException) as error:
        await service.register(email="student@example.com", password="secret123")
    assert error.value.status_code == 409
    assert getattr(error.value, "code", None) == "ACCOUNT_EXISTS"
    assert admin.admin.created == []
    assert mailer.sent == []


@pytest.mark.asyncio
async def test_register_refuses_to_create_user_when_mailer_is_not_configured() -> None:
    db = FakeDb()
    admin = FakeAdmin(db)
    service = make_service(db, admin, None)
    with pytest.raises(HTTPException) as error:
        await service.register(email="new@example.com", password="secret123")
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "EMAIL_NOT_CONFIGURED"
    assert admin.admin.created == []


@pytest.mark.asyncio
async def test_register_rolls_back_user_when_delivery_fails() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    mailer.error = EmailDeliveryError("SMTPAuthenticationError")
    service = make_service(db, admin, mailer)
    with pytest.raises(HTTPException) as error:
        await service.register(email="new@example.com", password="secret123")
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "EMAIL_DELIVERY_FAILED"
    assert len(admin.admin.deleted) == 1
    assert "secret123" not in str(error.value.detail)
    assert "new@example.com" not in str(error.value.detail)


@pytest.mark.asyncio
async def test_register_maps_duplicate_user_error_to_account_exists() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    admin.admin.create_error = FakeAuthError("User already registered")
    service = make_service(db, admin, mailer)
    with pytest.raises(HTTPException) as error:
        await service.register(email="new@example.com", password="secret123")
    assert error.value.status_code == 409
    assert getattr(error.value, "code", None) == "ACCOUNT_EXISTS"
    assert mailer.sent == []


@pytest.mark.asyncio
async def test_resend_enforces_cooldown_and_hourly_limit() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    with pytest.raises(HTTPException) as cooldown:
        await service.resend(email="student@example.com")
    assert cooldown.value.status_code == 429
    assert getattr(cooldown.value, "code", None) == "RATE_LIMITED"

    for row in db.codes:
        row["created_at"] = datetime.now(timezone.utc) - timedelta(hours=2)
    settings = make_settings(email_code_hourly_limit=1)
    limited_service = EmailVerificationService(db=db, admin=admin, mailer=mailer, settings=settings)
    db.codes[0]["created_at"] = datetime.now(timezone.utc) - timedelta(minutes=2)
    with pytest.raises(HTTPException) as hourly:
        await limited_service.resend(email="student@example.com")
    assert hourly.value.status_code == 429


@pytest.mark.asyncio
async def test_resend_rejects_confirmed_account_and_unknown_account() -> None:
    user_id = uuid4()
    db = FakeDb(
        {
            "confirmed@example.com": {"id": user_id, "email_confirmed_at": datetime.now(timezone.utc)},
            "pending@example.com": {"id": uuid4(), "email_confirmed_at": None},
        }
    )
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    with pytest.raises(HTTPException) as confirmed:
        await service.resend(email="confirmed@example.com")
    assert getattr(confirmed.value, "code", None) == "ALREADY_VERIFIED"
    with pytest.raises(HTTPException) as missing:
        await service.resend(email="missing@example.com")
    assert missing.value.status_code == 404
    assert getattr(missing.value, "code", None) == "ACCOUNT_NOT_FOUND"


@pytest.mark.asyncio
async def test_resend_replaces_old_code_and_keeps_old_code_on_delivery_failure() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    first_code = mailer.sent[-1]["code"]
    db.codes[0]["created_at"] = datetime.now(timezone.utc) - timedelta(minutes=5)

    mailer.error = EmailDeliveryError("SMTPServerDisconnected")
    with pytest.raises(HTTPException) as failed:
        await service.resend(email="student@example.com")
    assert getattr(failed.value, "code", None) == "EMAIL_DELIVERY_FAILED"
    assert len(db.codes) == 1
    assert db.codes[0]["consumed_at"] is None
    await service.verify(email="student@example.com", code=first_code)
    assert len(admin.admin.confirmed) == 1


@pytest.mark.asyncio
async def test_verify_confirms_user_once_and_accepts_correct_code() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    code = mailer.sent[0]["code"]
    result = await service.verify(email="Student@Example.com", code=f" {code} ")
    assert result == {"status": "verified", "email": "student@example.com"}
    assert len(admin.admin.confirmed) == 1
    assert admin.admin.confirm_calls[0][1] == {"email_confirm": True}
    assert all(row["consumed_at"] is not None for row in db.codes)

    db.users["student@example.com"]["email_confirmed_at"] = datetime.now(timezone.utc)
    again = await service.verify(email="student@example.com", code="000000" if code != "000000" else "111111")
    assert again["status"] == "verified"
    assert len(admin.admin.confirmed) == 1


@pytest.mark.asyncio
async def test_verify_counts_wrong_attempts_and_locks_after_limit() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    real_code = mailer.sent[0]["code"]
    wrong = "000000" if real_code != "000000" else "111111"
    for attempt in range(1, 5):
        with pytest.raises(HTTPException) as error:
            await service.verify(email="student@example.com", code=wrong)
        assert error.value.status_code == 400
        assert getattr(error.value, "code", None) == "VERIFICATION_INVALID"
        assert f"还可尝试 {5 - attempt} 次" in error.value.detail
        assert db.codes[0]["attempts"] == attempt
    with pytest.raises(HTTPException) as locked:
        await service.verify(email="student@example.com", code=wrong)
    assert getattr(locked.value, "code", None) == "VERIFICATION_TOO_MANY_ATTEMPTS"
    assert db.codes[0]["consumed_at"] is not None
    assert admin.admin.confirmed == []


@pytest.mark.asyncio
async def test_verify_rejects_expired_code_and_non_numeric_input() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    with pytest.raises(HTTPException) as non_numeric:
        await service.verify(email="student@example.com", code="abcdef")
    assert getattr(non_numeric.value, "code", None) == "VERIFICATION_INVALID"
    db.codes[0]["expires_at"] = datetime.now(timezone.utc) - timedelta(seconds=1)
    with pytest.raises(HTTPException) as expired:
        await service.verify(email="student@example.com", code=mailer.sent[0]["code"])
    assert expired.value.status_code == 400
    assert getattr(expired.value, "code", None) == "VERIFICATION_EXPIRED"
    assert db.codes[0]["consumed_at"] is not None


@pytest.mark.asyncio
async def test_verify_keeps_code_usable_when_admin_confirmation_fails() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    code = mailer.sent[0]["code"]
    admin.admin.confirm_error = RuntimeError("auth unavailable")
    with pytest.raises(HTTPException) as error:
        await service.verify(email="student@example.com", code=code)
    assert getattr(error.value, "code", None) == "VERIFICATION_UNAVAILABLE"
    assert db.codes[0]["consumed_at"] is None
    admin.admin.confirm_error = None
    result = await service.verify(email="student@example.com", code=code)
    assert result["status"] == "verified"


@pytest.mark.asyncio
async def test_resend_success_invalidates_old_code_and_new_code_verifies() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    first_code = mailer.sent[0]["code"]
    db.codes[0]["created_at"] = datetime.now(timezone.utc) - timedelta(minutes=5)

    result = await service.resend(email="student@example.com")
    assert result == {"status": "sent", "resend_cooldown_seconds": 60}
    assert len(mailer.sent) == 2
    second_code = mailer.sent[1]["code"]
    assert db.codes[0]["consumed_at"] is not None
    assert db.codes[1]["consumed_at"] is None
    assert code_matches(
        code_pepper(make_settings()),
        db.codes[1]["user_id"],
        PURPOSE_SIGNUP,
        second_code,
        db.codes[1]["code_hash"],
    )
    if first_code != second_code:
        with pytest.raises(HTTPException) as old_error:
            await service.verify(email="student@example.com", code=first_code)
        assert getattr(old_error.value, "code", None) == "VERIFICATION_INVALID"
    verified = await service.verify(email="student@example.com", code=second_code)
    assert verified["status"] == "verified"


@pytest.mark.asyncio
async def test_verify_accepts_older_active_code_when_multiple_codes_are_in_flight() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="secret123")
    first_code = mailer.sent[0]["code"]
    old_row = db.codes[0]
    old_row["created_at"] = datetime.now(timezone.utc) - timedelta(seconds=30)
    user_id = old_row["user_id"]
    second_code = "222222" if first_code != "222222" else "333333"
    db.codes.append(
        {
            "id": db.next_id,
            "user_id": user_id,
            "purpose": PURPOSE_SIGNUP,
            "code_hash": hash_verification_code(code_pepper(make_settings()), user_id, PURPOSE_SIGNUP, second_code),
            "expires_at": datetime.now(timezone.utc) + timedelta(minutes=10),
            "attempts": 0,
            "consumed_at": None,
            "created_at": datetime.now(timezone.utc),
        }
    )
    result = await service.verify(email="student@example.com", code=first_code)
    assert result["status"] == "verified"
    assert all(row["consumed_at"] is not None for row in db.codes)


@pytest.mark.asyncio
async def test_resend_without_mailer_returns_not_configured() -> None:
    db = FakeDb({"pending@example.com": {"id": uuid4(), "email_confirmed_at": None}})
    service = make_service(db, FakeAdmin(db), None)
    with pytest.raises(HTTPException) as error:
        await service.resend(email="pending@example.com")
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "EMAIL_NOT_CONFIGURED"


@pytest.mark.asyncio
async def test_register_rejects_password_over_bcrypt_byte_limit() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    with pytest.raises(HTTPException) as error:
        await service.register(email="student@example.com", password="密" * 25)
    assert error.value.status_code == 422
    assert getattr(error.value, "code", None) == "WEAK_PASSWORD"
    assert "72" in error.value.detail
    assert admin.admin.created == []
    assert mailer.sent == []


@pytest.mark.asyncio
async def test_register_rolls_back_user_when_code_storage_fails() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    db.fail_insert = True
    service = make_service(db, admin, mailer)
    with pytest.raises(HTTPException) as error:
        await service.register(email="student@example.com", password="secret123")
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "REGISTRATION_UNAVAILABLE"
    assert len(admin.admin.deleted) == 1
    assert db.users == {}
    assert mailer.sent == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "auth_error,status,code",
    [
        (FakeAuthError("weak password", code="weak_password"), 422, "WEAK_PASSWORD"),
        (FakeAuthError("invalid email address", code="validation_failed"), 422, "INVALID_EMAIL"),
        (FakeAuthError("upstream unavailable", status=500, code="unexpected"), 503, "REGISTRATION_UNAVAILABLE"),
    ],
)
async def test_register_maps_supabase_creation_errors(auth_error, status, code) -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    admin.admin.create_error = auth_error
    service = make_service(db, admin, mailer)
    with pytest.raises(HTTPException) as error:
        await service.register(email="student@example.com", password="secret123")
    assert error.value.status_code == status
    assert getattr(error.value, "code", None) == code
    assert mailer.sent == []


def test_smtp_ssl_mailer_verifies_certificates_and_sends(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(
        smtp_host="smtp.example.test",
        smtp_port=465,
        smtp_username="mailer@example.test",
        smtp_password="secret",
        smtp_from_email="mailer@example.test",
        smtp_use_ssl=True,
    )
    mailer = SmtpVerificationMailer(settings)
    assert mailer.ssl_context.verify_mode == ssl.CERT_REQUIRED
    assert mailer.ssl_context.check_hostname is True
    FakeSmtpClient.instances = []
    monkeypatch.setattr(email_module.smtplib, "SMTP_SSL", FakeSmtpClient)
    message = build_verification_email(
        from_email="mailer@example.test", from_name="AISpeak 爱说", to_email="student@example.com", code="123456", ttl_seconds=600
    )
    mailer._send_sync(message)
    assert len(FakeSmtpClient.instances) == 1
    client = FakeSmtpClient.instances[0]
    assert client.context is mailer.ssl_context
    assert not any(isinstance(call, tuple) and call[0] == "starttls" for call in client.calls)
    assert ("login", "mailer@example.test", "secret") in client.calls
    assert any(isinstance(call, tuple) and call[0] == "send" for call in client.calls)


def test_smtp_starttls_mailer_uses_verified_context(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(
        smtp_host="smtp.example.test",
        smtp_port=587,
        smtp_username="mailer@example.test",
        smtp_password="secret",
        smtp_from_email="mailer@example.test",
        smtp_use_ssl=False,
        smtp_starttls=True,
    )
    mailer = SmtpVerificationMailer(settings)
    FakeSmtpClient.instances = []
    monkeypatch.setattr(email_module.smtplib, "SMTP", FakeSmtpClient)
    message = build_verification_email(
        from_email="mailer@example.test", from_name="AISpeak 爱说", to_email="student@example.com", code="654321", ttl_seconds=600
    )
    mailer._send_sync(message)
    client = FakeSmtpClient.instances[0]
    starttls_calls = [call for call in client.calls if isinstance(call, tuple) and call[0] == "starttls"]
    assert starttls_calls == [("starttls", mailer.ssl_context)]
    assert client.calls.count("ehlo") == 2
    assert ("login", "mailer@example.test", "secret") in client.calls
    assert any(isinstance(call, tuple) and call[0] == "send" for call in client.calls)


def test_smtp_mailer_maps_authentication_failure_to_delivery_error(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_settings(
        smtp_host="smtp.example.test",
        smtp_port=465,
        smtp_username="mailer@example.test",
        smtp_password="wrong",
        smtp_from_email="mailer@example.test",
        smtp_use_ssl=True,
    )
    mailer = SmtpVerificationMailer(settings)
    monkeypatch.setattr(email_module.smtplib, "SMTP_SSL", FailingSmtpClient)
    message = build_verification_email(
        from_email="mailer@example.test", from_name="AISpeak 爱说", to_email="student@example.com", code="123456", ttl_seconds=600
    )
    with pytest.raises(EmailDeliveryError, match="SMTPAuthenticationError"):
        mailer._send_sync(message)


@pytest.mark.parametrize(
    "overrides",
    [
        {"smtp_host": None},
        {"smtp_username": None},
        {"smtp_password": None},
    ],
)
def test_smtp_configured_requires_host_username_and_password(overrides: dict) -> None:
    values = {
        "smtp_host": "smtp.example.test",
        "smtp_username": "mailer@example.test",
        "smtp_password": "secret",
        "smtp_from_email": "mailer@example.test",
    }
    values.update(overrides)
    settings = make_settings(**values)
    assert settings.smtp_configured is False
    assert build_mailer(settings) is None


def test_smtp_from_email_falls_back_to_username() -> None:
    settings = make_settings(
        smtp_host="smtp.example.test",
        smtp_username="mailer@example.test",
        smtp_password="secret",
        smtp_from_email=None,
    )
    mailer = build_mailer(settings)
    assert isinstance(mailer, SmtpVerificationMailer)
    assert mailer.from_email == "mailer@example.test"


@pytest.mark.asyncio
async def test_auth_ip_rate_limit_hashes_client_ip_and_rejects_over_limit() -> None:
    redis = FakeRedis()
    request = FakeRequest("203.0.113.9", redis=redis)
    for _ in range(3):
        await auth_api.enforce_auth_ip_limit(request, "register", 3, 600)
    with pytest.raises(HTTPException) as error:
        await auth_api.enforce_auth_ip_limit(request, "register", 3, 600)
    assert error.value.status_code == 429
    assert all("203.0.113.9" not in key for key in redis.values)


@pytest.mark.asyncio
async def test_auth_ip_rate_limit_uses_forwarded_client_when_trusted(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth_api, "get_settings", lambda: make_settings(trust_proxy_headers=True))
    redis = FakeRedis()
    first = FakeRequest("10.0.0.1", redis=redis, headers={"x-forwarded-for": "198.51.100.7, 10.0.0.1"})
    second = FakeRequest("10.0.0.1", redis=redis, headers={"x-forwarded-for": "198.51.100.8, 10.0.0.1"})
    await auth_api.enforce_auth_ip_limit(first, "register", 1, 600)
    with pytest.raises(HTTPException) as error:
        await auth_api.enforce_auth_ip_limit(first, "register", 1, 600)
    assert error.value.status_code == 429
    await auth_api.enforce_auth_ip_limit(second, "register", 1, 600)


@pytest.mark.asyncio
async def test_auth_ip_rate_limit_fails_closed_in_production_when_redis_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth_api, "get_settings", lambda: make_settings(environment="production", cors_origins=[]))
    request = FakeRequest("203.0.113.9", redis=None)
    with pytest.raises(HTTPException) as error:
        await auth_api.enforce_auth_ip_limit(request, "register", 3, 600)
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "RATE_LIMIT_UNAVAILABLE"


class SlowRedis:
    async def incr(self, key: str) -> int:
        import asyncio
        await asyncio.sleep(1)
        return 1

    async def expire(self, key: str, seconds: int) -> bool:
        return True


@pytest.mark.asyncio
async def test_auth_ip_rate_limit_times_out_fast_in_development(monkeypatch: pytest.MonkeyPatch) -> None:
    import time
    monkeypatch.setattr(auth_api, "AUTH_RATE_LIMIT_TIMEOUT_SECONDS", 0.02)
    request = FakeRequest("203.0.113.9", redis=SlowRedis())
    started = time.perf_counter()
    await auth_api.enforce_auth_ip_limit(request, "register", 3, 600)
    assert time.perf_counter() - started < 0.5


@pytest.mark.asyncio
async def test_auth_ip_rate_limit_times_out_closed_in_production(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(auth_api, "get_settings", lambda: make_settings(environment="production", cors_origins=[]))
    monkeypatch.setattr(auth_api, "AUTH_RATE_LIMIT_TIMEOUT_SECONDS", 0.02)
    request = FakeRequest("203.0.113.9", redis=SlowRedis())
    with pytest.raises(HTTPException) as error:
        await auth_api.enforce_auth_ip_limit(request, "register", 3, 600)
    assert error.value.status_code == 503
    assert getattr(error.value, "code", None) == "RATE_LIMIT_UNAVAILABLE"


def test_reset_email_content_and_code_binding() -> None:
    message = build_verification_email(
        from_email="noreply@example.com",
        from_name="AISpeak 爱说",
        to_email="student@example.com",
        code="778899",
        ttl_seconds=600,
        kind=PURPOSE_RESET,
    )
    assert "重置密码验证码" in message["Subject"]
    plain = message.get_body(preferencelist=("plain",)).get_content()
    html_body = message.get_body(preferencelist=("html",)).get_content()
    assert "778899" in plain and "778899" in html_body
    assert "密码不会被修改" in plain
    settings = make_settings()
    pepper = code_pepper(settings)
    user_id = uuid4()
    digest = hash_verification_code(pepper, user_id, PURPOSE_RESET, "778899")
    assert code_matches(pepper, user_id, PURPOSE_RESET, "778899", digest)
    assert not code_matches(pepper, user_id, PURPOSE_SIGNUP, "778899", digest)


@pytest.mark.asyncio
async def test_register_existing_account_reports_verified_flag() -> None:
    user_id = uuid4()
    db = FakeDb({"confirmed@example.com": {"id": user_id, "email_confirmed_at": datetime.now(timezone.utc)}})
    service = make_service(db, FakeAdmin(db), FakeMailer())
    with pytest.raises(HTTPException) as error:
        await service.register(email="confirmed@example.com", password="secret123")
    assert error.value.status_code == 409
    assert getattr(error.value, "extra", None) == {"email_verified": True}

    db.users["pending@example.com"] = {"id": uuid4(), "email_confirmed_at": None}
    with pytest.raises(HTTPException) as pending_error:
        await service.register(email="pending@example.com", password="secret123")
    assert getattr(pending_error.value, "extra", None) == {"email_verified": False}


@pytest.mark.asyncio
async def test_request_password_reset_sends_reset_code_and_reports_status() -> None:
    user_id = uuid4()
    db = FakeDb({"confirmed@example.com": {"id": user_id, "email_confirmed_at": datetime.now(timezone.utc)}})
    admin = FakeAdmin(db)
    mailer = FakeMailer()
    service = make_service(db, admin, mailer)
    result = await service.request_password_reset(email=" Confirmed@Example.com ")
    assert result["status"] == "sent"
    assert result["email"] == "confirmed@example.com"
    assert result["email_verified"] is True
    assert result["resend_cooldown_seconds"] == 60
    assert len(mailer.sent) == 1
    assert mailer.sent[0]["kind"] == PURPOSE_RESET
    assert db.codes[0]["purpose"] == PURPOSE_RESET
    assert code_matches(
        code_pepper(make_settings()),
        user_id,
        PURPOSE_RESET,
        mailer.sent[0]["code"],
        db.codes[0]["code_hash"],
    )
    with pytest.raises(HTTPException) as cooldown:
        await service.request_password_reset(email="confirmed@example.com")
    assert cooldown.value.status_code == 429


@pytest.mark.asyncio
async def test_request_password_reset_rejects_unknown_account_and_missing_mailer() -> None:
    db = FakeDb()
    service = make_service(db, FakeAdmin(db), FakeMailer())
    with pytest.raises(HTTPException) as missing:
        await service.request_password_reset(email="missing@example.com")
    assert missing.value.status_code == 404
    assert getattr(missing.value, "code", None) == "ACCOUNT_NOT_FOUND"

    db.users["pending@example.com"] = {"id": uuid4(), "email_confirmed_at": None}
    no_mailer = make_service(db, FakeAdmin(db), None)
    with pytest.raises(HTTPException) as unconfigured:
        await no_mailer.request_password_reset(email="pending@example.com")
    assert unconfigured.value.status_code == 503
    assert getattr(unconfigured.value, "code", None) == "EMAIL_NOT_CONFIGURED"


@pytest.mark.asyncio
async def test_reset_password_updates_password_confirms_email_and_consumes_code() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="original123")
    reset_result = await service.request_password_reset(email="student@example.com")
    assert reset_result["email_verified"] is False
    reset_code = [item for item in mailer.sent if item["kind"] == PURPOSE_RESET][-1]["code"]
    user_id = next(iter(db.users.values()))["id"]
    result = await service.reset_password(email="student@example.com", code=reset_code, new_password="new-secret-456")
    assert result == {"status": "reset", "email": "student@example.com"}
    assert admin.admin.update_calls[-1] == (str(user_id), {"password": "new-secret-456", "email_confirm": True})
    assert db.users["student@example.com"]["email_confirmed_at"] is not None
    assert all(row["consumed_at"] is not None for row in db.codes)


@pytest.mark.asyncio
async def test_reset_codes_and_signup_codes_are_not_interchangeable() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.register(email="student@example.com", password="original123")
    signup_code = mailer.sent[0]["code"]
    with pytest.raises(HTTPException) as wrong_purpose:
        await service.reset_password(email="student@example.com", code=signup_code, new_password="new-secret-456")
    assert getattr(wrong_purpose.value, "code", None) == "VERIFICATION_INVALID"
    assert admin.admin.update_calls == []

    await service.request_password_reset(email="student@example.com")
    reset_code = mailer.sent[-1]["code"]
    with pytest.raises(HTTPException) as verify_wrong_purpose:
        await service.verify(email="student@example.com", code=reset_code)
    assert getattr(verify_wrong_purpose.value, "code", None) == "VERIFICATION_INVALID"
    assert admin.admin.confirmed == []


@pytest.mark.asyncio
async def test_reset_password_validates_password_and_attempt_limit() -> None:
    db = FakeDb({"confirmed@example.com": {"id": uuid4(), "email_confirmed_at": datetime.now(timezone.utc)}})
    admin, mailer = FakeAdmin(db), FakeMailer()
    service = make_service(db, admin, mailer)
    await service.request_password_reset(email="confirmed@example.com")
    code = mailer.sent[0]["code"]
    with pytest.raises(HTTPException) as too_long:
        await service.reset_password(email="confirmed@example.com", code=code, new_password="密" * 25)
    assert getattr(too_long.value, "code", None) == "WEAK_PASSWORD"
    with pytest.raises(HTTPException) as short:
        await service.reset_password(email="confirmed@example.com", code=code, new_password="123")
    assert getattr(short.value, "code", None) == "WEAK_PASSWORD"

    wrong = "000000" if code != "000000" else "111111"
    for attempt in range(1, 5):
        with pytest.raises(HTTPException) as error:
            await service.reset_password(email="confirmed@example.com", code=wrong, new_password="new-secret-456")
        assert error.value.status_code == 400
        assert f"还可尝试 {5 - attempt} 次" in error.value.detail
    with pytest.raises(HTTPException) as locked:
        await service.reset_password(email="confirmed@example.com", code=wrong, new_password="new-secret-456")
    assert getattr(locked.value, "code", None) == "VERIFICATION_TOO_MANY_ATTEMPTS"
    assert admin.admin.update_calls == []


def test_password_reset_routes_and_account_exists_metadata() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    override_auth_dependencies(db, admin, mailer)
    client = TestClient(app)
    try:
        created = client.post("/api/v1/auth/register", json={"email": "student@example.com", "password": "original123"})
        assert created.status_code == 202
        signup_code = mailer.sent[0]["code"]

        duplicate = client.post("/api/v1/auth/register", json={"email": "student@example.com", "password": "original123"})
        assert duplicate.status_code == 409
        assert duplicate.json()["code"] == "ACCOUNT_EXISTS"
        assert duplicate.json()["email_verified"] is False

        unknown = client.post("/api/v1/auth/password-reset/request", json={"email": "missing@example.com"})
        assert unknown.status_code == 404
        assert unknown.json()["code"] == "ACCOUNT_NOT_FOUND"

        requested = client.post("/api/v1/auth/password-reset/request", json={"email": "student@example.com"})
        assert requested.status_code == 202
        assert requested.json()["email_verified"] is False
        assert requested.json()["resend_cooldown_seconds"] == 60
        reset_code = mailer.sent[-1]["code"]
        assert mailer.sent[-1]["kind"] == PURPOSE_RESET

        wrong = client.post("/api/v1/auth/password-reset/confirm", json={"email": "student@example.com", "code": signup_code, "new_password": "new-secret-456"})
        assert wrong.status_code == 400
        assert wrong.json()["code"] == "VERIFICATION_INVALID"

        reset = client.post("/api/v1/auth/password-reset/confirm", json={"email": "student@example.com", "code": reset_code, "new_password": "new-secret-456"})
        assert reset.status_code == 200
        assert reset.json() == {"status": "reset", "email": "student@example.com"}
        assert admin.admin.update_calls[-1][1] == {"password": "new-secret-456", "email_confirm": True}

        duplicate_after = client.post("/api/v1/auth/register", json={"email": "student@example.com", "password": "original123"})
        assert duplicate_after.status_code == 409
        assert duplicate_after.json()["email_verified"] is True
    finally:
        clear_auth_dependencies()


def test_production_smtp_must_use_tls() -> None:
    with pytest.raises(ValueError, match="Production SMTP must use SSL or STARTTLS"):
        make_settings(
            environment="production",
            cors_origins=[],
            smtp_host="smtp.example.test",
            smtp_username="mailer@example.test",
            smtp_password="secret",
            smtp_from_email="mailer@example.test",
            smtp_use_ssl=False,
            smtp_starttls=False,
        )
    secure = make_settings(
        environment="production",
        cors_origins=[],
        smtp_host="smtp.example.test",
        smtp_username="mailer@example.test",
        smtp_password="secret",
        smtp_from_email="mailer@example.test",
        smtp_use_ssl=False,
        smtp_starttls=True,
    )
    assert secure.smtp_configured is True


def test_build_mailer_requires_complete_smtp_settings() -> None:
    unconfigured = make_settings(smtp_host=None, smtp_username=None, smtp_password=None, smtp_from_email=None)
    assert unconfigured.smtp_configured is False
    assert build_mailer(unconfigured) is None
    configured = make_settings(
        smtp_host="smtp.example.test",
        smtp_port=465,
        smtp_username="mailer@example.test",
        smtp_password="secret",
        smtp_from_email="mailer@example.test",
        smtp_use_ssl=True,
    )
    assert configured.smtp_configured is True
    assert build_mailer(configured) is not None


def test_auth_routes_report_unconfigured_mailer_before_creating_users() -> None:
    db = FakeDb()
    admin = FakeAdmin(db)
    override_auth_dependencies(db, admin, None)
    client = TestClient(app)
    try:
        response = client.post("/api/v1/auth/register", json={"email": "new@example.com", "password": "secret123"})
        assert response.status_code == 503
        assert response.json()["code"] == "EMAIL_NOT_CONFIGURED"
        assert admin.admin.created == []

        db.users["old@example.com"] = {"id": uuid4(), "email_confirmed_at": datetime.now(timezone.utc)}
        existing = client.post("/api/v1/auth/register", json={"email": "old@example.com", "password": "secret123"})
        assert existing.status_code == 409
        assert existing.json()["code"] == "ACCOUNT_EXISTS"

        resend = client.post("/api/v1/auth/resend-verification", json={"email": "pending@example.com"})
        assert resend.status_code == 404
    finally:
        clear_auth_dependencies()


def test_auth_routes_return_problem_codes_without_leaking_secrets() -> None:
    db = FakeDb()
    admin, mailer = FakeAdmin(db), FakeMailer()
    override_auth_dependencies(db, admin, mailer)
    client = TestClient(app)
    try:
        created = client.post("/api/v1/auth/register", json={"email": "New@Example.com", "password": "secret123", "nickname": "新同学"})
        assert created.status_code == 202
        assert created.json()["status"] == "verification_sent"
        assert created.json()["expires_in_seconds"] == 600
        assert created.json()["resend_cooldown_seconds"] == 60
        code = mailer.sent[0]["code"]

        duplicate = client.post("/api/v1/auth/register", json={"email": "new@example.com", "password": "secret123"})
        assert duplicate.status_code == 409
        assert duplicate.headers["content-type"] == "application/problem+json"
        assert duplicate.json()["code"] == "ACCOUNT_EXISTS"
        assert "new@example.com" not in duplicate.text

        cooldown = client.post("/api/v1/auth/resend-verification", json={"email": "new@example.com"})
        assert cooldown.status_code == 429
        assert cooldown.json()["code"] == "RATE_LIMITED"
        db.codes[0]["created_at"] = datetime.now(timezone.utc) - timedelta(minutes=2)
        resent = client.post("/api/v1/auth/resend-verification", json={"email": "new@example.com"})
        assert resent.status_code == 202
        assert resent.json() == {"status": "sent", "resend_cooldown_seconds": 60}
        code = mailer.sent[-1]["code"]

        wrong = client.post("/api/v1/auth/verify-email", json={"email": "new@example.com", "code": "000000" if code != "000000" else "111111"})
        assert wrong.status_code == 400
        assert wrong.json()["code"] == "VERIFICATION_INVALID"
        assert "000000" not in wrong.text and "111111" not in wrong.text

        verified = client.post("/api/v1/auth/verify-email", json={"email": "new@example.com", "code": code})
        assert verified.status_code == 200
        assert verified.json()["status"] == "verified"
        assert len(admin.admin.confirmed) == 1

        already = client.post("/api/v1/auth/resend-verification", json={"email": "new@example.com"})
        assert already.status_code == 409
        assert already.json()["code"] == "ALREADY_VERIFIED"

        extra = client.post("/api/v1/auth/register", json={"email": "x@example.com", "password": "secret123", "role": "admin"})
        assert extra.status_code == 422
        assert extra.json()["code"] == "VALIDATION_ERROR"
    finally:
        clear_auth_dependencies()


@pytest.mark.asyncio
async def test_smtp_delivery_releases_database_connection() -> None:
    db = FakeDb()
    admin = FakeAdmin(db)
    state = {"connected": True, "released_during_send": False, "acquired_after": False}

    class ReleasableDb(FakeDb):
        async def release(self):
            state["connected"] = False

        async def acquire(self):
            if state["connected"] is False and state.get("sent"):
                state["acquired_after"] = True
            state["connected"] = True

    releasable = ReleasableDb({"pending@example.com": {"id": uuid4(), "email_confirmed_at": None}})
    admin = FakeAdmin(releasable)

    class InspectingMailer(FakeMailer):
        async def send_code(self, **kwargs):
            state["released_during_send"] = state["connected"] is False
            state["sent"] = True
            await super().send_code(**kwargs)

    mailer = InspectingMailer()
    service = EmailVerificationService(db=releasable, admin=admin, mailer=mailer, settings=make_settings())
    await service.resend(email="pending@example.com")
    assert state["released_during_send"] is True
    assert state["connected"] is True
    assert state["acquired_after"] is True
    assert len(mailer.sent) == 1
