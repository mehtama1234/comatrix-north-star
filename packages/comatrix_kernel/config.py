"""Production Runtime Configuration & Fail-Closed Security Validator (Layer 1, ADR-0027)."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any

_WEAK_DEFAULTS = frozenset(
    {
        "",
        "nda-demo-token",
        "dev-comatrix-ledger-secret",
        "dev-comatrix-release-secret",
        "changeme",
        "secret",
    }
)


@dataclass(frozen=True)
class RuntimeConfig:
    env: str
    data_dir: Path | None
    nda_token: str
    hmac_secret: str
    max_body_bytes: int = 1_048_576  # 1 MiB
    rate_limit_rpm: int = 120

    @classmethod
    def from_env(
        cls,
        *,
        env: str | None = None,
        data_dir: str | Path | None = None,
        nda_token: str | None = None,
        hmac_secret: str | None = None,
        max_body_bytes: int | None = None,
        rate_limit_rpm: int | None = None,
    ) -> RuntimeConfig:
        resolved_env = (env or os.environ.get("COMATRIX_ENV", "development")).strip().lower()
        raw_dir = data_dir if data_dir is not None else os.environ.get("COMATRIX_DATA_DIR")
        resolved_dir = Path(raw_dir) if raw_dir else None
        resolved_token = nda_token if nda_token is not None else os.environ.get("COMATRIX_NDA_TOKEN", "nda-demo-token")
        resolved_hmac = (
            hmac_secret
            if hmac_secret is not None
            else os.environ.get("COMATRIX_HMAC_SECRET", "dev-comatrix-ledger-secret")
        )
        cfg = cls(
            env=resolved_env,
            data_dir=resolved_dir,
            nda_token=resolved_token,
            hmac_secret=resolved_hmac,
            max_body_bytes=int(max_body_bytes or os.environ.get("COMATRIX_MAX_BODY_BYTES", "1048576")),
            rate_limit_rpm=int(rate_limit_rpm or os.environ.get("COMATRIX_RATE_LIMIT_RPM", "120")),
        )
        cfg.validate_fail_closed()
        return cfg

    def validate_fail_closed(self) -> None:
        if self.env == "production":
            errors: list[str] = []
            if self.nda_token in _WEAK_DEFAULTS or len(self.nda_token) < 16:
                errors.append("COMATRIX_NDA_TOKEN must be a strong secret (>= 16 chars) in production")
            if self.hmac_secret in _WEAK_DEFAULTS or len(self.hmac_secret) < 16:
                errors.append("COMATRIX_HMAC_SECRET must be a strong secret (>= 16 chars) in production")
            if errors:
                raise RuntimeError("Fail-closed production config error: " + "; ".join(errors))

    def to_safe_dict(self) -> dict[str, Any]:
        return {
            "env": self.env,
            "data_dir": str(self.data_dir) if self.data_dir else ":memory:",
            "nda_token_configured": self.nda_token not in _WEAK_DEFAULTS,
            "hmac_secret_configured": self.hmac_secret not in _WEAK_DEFAULTS,
            "max_body_bytes": self.max_body_bytes,
            "rate_limit_rpm": self.rate_limit_rpm,
        }
