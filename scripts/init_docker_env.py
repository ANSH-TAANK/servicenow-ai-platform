"""Create a private local Docker smoke-test environment without reading .env."""
from pathlib import Path
import os
import secrets

root = Path(__file__).resolve().parent.parent
target = root / ".env.docker"
template = (root / "docker.env.example").read_text(encoding="utf-8")
keys = ("DOCKER_DB_PASSWORD", "ACCESS_TOKEN_SECRET", "REFRESH_TOKEN_SECRET", "WEBHOOK_API_KEY")
for key in keys:
    placeholder = f"{key}=__GENERATE__"
    if template.count(placeholder) != 1:
        raise SystemExit(f"Invalid template placeholder: {key}")
    template = template.replace(placeholder, f"{key}={secrets.token_hex(48)}")

# Exclusive creation prevents replacing credentials for an existing DB volume.
try:
    with os.fdopen(os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "w", encoding="utf-8", newline="\n") as stream:
        stream.write(template)
except FileExistsError:
    raise SystemExit(".env.docker already exists; kept unchanged.")
print("Created .env.docker with generated local secrets and inactive integration credentials.")
