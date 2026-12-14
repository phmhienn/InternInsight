"""Create the local Compose configuration once. Never overwrite existing credentials."""

import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
(root / ".local" / "docker").mkdir(parents=True, exist_ok=True)
if not (root / ".env").exists():
    fd = os.open(root / ".env", os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "w") as f:
        for name in ["PL_OWNER", "PL_APP"]:
            f.write(f"{name}={secrets.token_hex(32)}\n")
