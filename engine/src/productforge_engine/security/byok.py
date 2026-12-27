"""Authenticated Encrypted BYOK API Key Vault (Encrypt-then-MAC, pure stdlib)."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
from pathlib import Path

from pydantic import BaseModel, Field

from ..models.project import utc_now_iso

ALLOWED_BYOK_PROVIDERS = {"api:gemini", "api:openai", "api:anthropic"}


class MaskedKeyInfo(BaseModel):
    provider_id: str
    masked_key: str
    owner_email: str
    updated_at: str = Field(default_factory=utc_now_iso)


def _mask_secret(raw: str) -> str:
    s = raw.strip()
    if len(s) <= 8:
        return "****"
    return f"{s[:4]}...{s[-4:]}"


def _derive_keys(master_secret: bytes, salt: bytes) -> tuple[bytes, bytes]:
    dk = hashlib.pbkdf2_hmac("sha256", master_secret, salt, 100_000, dklen=64)
    return dk[:32], dk[32:]


def _ctr_xor(enc_key: bytes, nonce: bytes, data: bytes) -> bytes:
    out = bytearray(len(data))
    counter = 0
    pos = 0
    while pos < len(data):
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        take = min(len(block), len(data) - pos)
        for i in range(take):
            out[pos + i] = data[pos + i] ^ block[i]
        pos += take
        counter += 1
    return bytes(out)


class BYOKVault:
    """Stores user-supplied API keys encrypted at rest outside project workspaces."""

    def __init__(self, workspaces_dir: Path, master_secret: str) -> None:
        self.master_secret = master_secret.encode("utf-8")
        self.store_dir = workspaces_dir / ".jarvis_memory"
        self.store_dir.mkdir(parents=True, exist_ok=True)
        self.vault_file = self.store_dir / "byok_vault.json"

    def _load_raw(self) -> dict[str, dict]:
        if not self.vault_file.exists():
            return {}
        return json.loads(self.vault_file.read_text(encoding="utf-8"))

    def _save_raw(self, data: dict[str, dict]) -> None:
        self.vault_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def _encrypt(self, plaintext: str) -> dict[str, str]:
        salt = secrets.token_bytes(16)
        nonce = secrets.token_bytes(16)
        enc_key, mac_key = _derive_keys(self.master_secret, salt)
        ct = _ctr_xor(enc_key, nonce, plaintext.encode("utf-8"))
        tag = hmac.new(mac_key, salt + nonce + ct, hashlib.sha256).digest()
        return {
            "salt": base64.b64encode(salt).decode("ascii"),
            "nonce": base64.b64encode(nonce).decode("ascii"),
            "ct": base64.b64encode(ct).decode("ascii"),
            "tag": base64.b64encode(tag).decode("ascii"),
        }

    def _decrypt(self, record: dict[str, str]) -> str:
        salt = base64.b64decode(record["salt"])
        nonce = base64.b64decode(record["nonce"])
        ct = base64.b64decode(record["ct"])
        tag = base64.b64decode(record["tag"])
        enc_key, mac_key = _derive_keys(self.master_secret, salt)
        expected = hmac.new(mac_key, salt + nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, tag):
            raise ValueError("Falha de integridade ao decifrar chave BYOK (verifique JARVIS_MASTER_SECRET).")
        return _ctr_xor(enc_key, nonce, ct).decode("utf-8")

    def set_key(self, provider_id: str, api_key: str, owner_email: str = "owner@auronforge.local") -> MaskedKeyInfo:
        if provider_id not in ALLOWED_BYOK_PROVIDERS:
            raise ValueError(f"Provedor BYOK inválido '{provider_id}'. Suportados: {', '.join(sorted(ALLOWED_BYOK_PROVIDERS))}")
        cleaned = api_key.strip()
        if len(cleaned) < 8:
            raise ValueError("Chave de API muito curta.")
        data = self._load_raw()
        now = utc_now_iso()
        masked = _mask_secret(cleaned)
        data[provider_id] = {
            "cipher": self._encrypt(cleaned),
            "masked_key": masked,
            "owner_email": owner_email,
            "updated_at": now,
        }
        self._save_raw(data)
        return MaskedKeyInfo(provider_id=provider_id, masked_key=masked, owner_email=owner_email, updated_at=now)

    def get_key(self, provider_id: str) -> str | None:
        data = self._load_raw()
        entry = data.get(provider_id)
        if not entry:
            return None
        try:
            return self._decrypt(entry["cipher"])
        except Exception:
            return None

    def delete_key(self, provider_id: str) -> bool:
        data = self._load_raw()
        if provider_id not in data:
            return False
        del data[provider_id]
        self._save_raw(data)
        return True

    def list_masked_keys(self) -> list[MaskedKeyInfo]:
        data = self._load_raw()
        return [
            MaskedKeyInfo(
                provider_id=pid,
                masked_key=str(entry.get("masked_key", "****")),
                owner_email=str(entry.get("owner_email", "")),
                updated_at=str(entry.get("updated_at", "")),
            )
            for pid, entry in sorted(data.items())
        ]
