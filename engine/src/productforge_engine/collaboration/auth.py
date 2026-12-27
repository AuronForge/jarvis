"""Passwordless 6-digit Email OTP Auth & HMAC Session Tokens (local-first & Beta/Cloud ready)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from pathlib import Path

from pydantic import BaseModel, Field

from ..models.project import utc_now_iso


class AuthUser(BaseModel):
    email: str
    name: str
    role: str = "owner"  # owner | editor | viewer
    created_at: str = Field(default_factory=utc_now_iso)


class OTPChallengeResult(BaseModel):
    email: str
    expires_in_seconds: int = 300
    dev_otp_preview: str | None = None
    message: str


class SessionTokenResponse(BaseModel):
    token: str
    user: AuthUser


class AuthManager:
    """Manages team members, 6-digit OTP challenges, and stateless HMAC-SHA256 session tokens."""

    def __init__(
        self,
        workspaces_dir: Path,
        master_secret: str,
        auth_mode: str = "local",
        admin_email: str = "admin@auronforge.local",
        expose_dev_otp: bool = True,
    ) -> None:
        self.auth_mode = auth_mode.lower()
        self.secret = master_secret.encode("utf-8")
        self.expose_dev_otp = expose_dev_otp
        self.store_dir = workspaces_dir / ".jarvis_memory"
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.users_file = self.store_dir / "users.json"
        self._pending_otps: dict[str, tuple[str, float]] = {}

        if not self.users_file.exists():
            self._save_users([AuthUser(email=admin_email.lower(), name="Owner Local", role="owner")])

    def _save_users(self, users: list[AuthUser]) -> None:
        self.users_file.write_text(
            json.dumps([u.model_dump() for u in users], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def list_users(self) -> list[AuthUser]:
        if not self.users_file.exists():
            return []
        raw = json.loads(self.users_file.read_text(encoding="utf-8"))
        return [AuthUser.model_validate(item) for item in raw]

    def upsert_member(self, email: str, name: str, role: str = "editor") -> AuthUser:
        clean_email = email.strip().lower()
        clean_role = role if role in ("owner", "editor", "viewer") else "editor"
        users = self.list_users()
        for idx, u in enumerate(users):
            if u.email == clean_email:
                updated = u.model_copy(update={"name": name.strip() or u.name, "role": clean_role})
                users[idx] = updated
                self._save_users(users)
                return updated
        created = AuthUser(email=clean_email, name=name.strip() or clean_email.split("@")[0], role=clean_role)
        users.append(created)
        self._save_users(users)
        return created

    def request_otp(self, email: str) -> OTPChallengeResult:
        clean_email = email.strip().lower()
        # Auto-register invited or first-time colleague as editor in Beta dev mode
        existing = {u.email for u in self.list_users()}
        if clean_email not in existing:
            self.upsert_member(clean_email, clean_email.split("@")[0].title(), role="editor")

        code = f"{secrets.randbelow(1_000_000):06d}"
        self._pending_otps[clean_email] = (code, time.time() + 300)
        return OTPChallengeResult(
            email=clean_email,
            expires_in_seconds=300,
            dev_otp_preview=code if self.expose_dev_otp else None,
            message=f"Código OTP de 6 dígitos gerado para {clean_email}."
            + (f" (Preview local/dev: {code})" if self.expose_dev_otp else ""),
        )

    def _sign_token(self, user: AuthUser) -> str:
        payload = json.dumps(
            {"email": user.email, "name": user.name, "role": user.role, "exp": int(time.time()) + 86400 * 7},
            separators=(",", ":"),
        ).encode("utf-8")
        b64_payload = base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")
        sig = hmac.new(self.secret, b64_payload.encode("ascii"), hashlib.sha256).hexdigest()
        return f"{b64_payload}.{sig}"

    def verify_otp(self, email: str, code: str) -> SessionTokenResponse:
        clean_email = email.strip().lower()
        record = self._pending_otps.get(clean_email)
        if not record:
            raise ValueError("Nenhum código OTP ativo para este e-mail. Solicite um novo código.")
        expected, expires_at = record
        if time.time() > expires_at:
            self._pending_otps.pop(clean_email, None)
            raise ValueError("Código OTP expirado. Solicite um novo código.")
        if not hmac.compare_digest(expected, code.strip()):
            raise ValueError("Código OTP inválido.")

        self._pending_otps.pop(clean_email, None)
        user = next((u for u in self.list_users() if u.email == clean_email), None)
        if not user:
            user = self.upsert_member(clean_email, clean_email.split("@")[0].title(), role="editor")
        return SessionTokenResponse(token=self._sign_token(user), user=user)

    def verify_token(self, token: str | None) -> AuthUser | None:
        if not token:
            return None
        parts = token.strip().split(".")
        if len(parts) != 2:
            return None
        b64_payload, sig = parts
        expected_sig = hmac.new(self.secret, b64_payload.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_sig, sig):
            return None
        padded = b64_payload + "=" * ((4 - len(b64_payload) % 4) % 4)
        try:
            data = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
            if int(data.get("exp", 0)) < int(time.time()):
                return None
            return AuthUser(
                email=str(data["email"]),
                name=str(data.get("name") or data["email"]),
                role=str(data.get("role") or "editor"),
            )
        except Exception:
            return None

    def resolve_actor(self, token: str | None = None, header_actor: str | None = None) -> AuthUser:
        """Resolve current user from Bearer token, or fallback to local owner in `local` mode."""
        verified = self.verify_token(token)
        if verified:
            return verified
        if self.auth_mode == "otp":
            raise PermissionError("Autenticação OTP obrigatória (envie Authorization: Bearer <token>).")
        if header_actor and header_actor.strip():
            return AuthUser(email=f"{header_actor.strip().lower().replace(' ', '.')}@local", name=header_actor.strip(), role="owner")
        users = self.list_users()
        return users[0] if users else AuthUser(email="owner@auronforge.local", name="Owner Local", role="owner")
