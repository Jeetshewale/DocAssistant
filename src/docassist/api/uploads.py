import os
import re
import tempfile
from pathlib import Path

from fastapi import UploadFile

# Each allowed type and the bytes its real files start with.
ALLOWED = {".pdf": b"%PDF-", ".docx": b"PK\x03\x04"}
CHUNK = 1024 * 1024


class UploadRejected(ValueError):
    def __init__(self, message: str, status: int = 400) -> None:
        super().__init__(message)
        self.status = status


def safe_filename(name: str | None) -> str:
    """Keep only the last part of the name, with safe characters."""
    base = re.split(r"[\\/]", name or "")[-1]  # drops folders, with / or \, on any OS
    base = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip(" .")
    return base[:120] or "document"


def save_upload(file: UploadFile, max_bytes: int, folder: Path) -> tuple[Path, str]:
    """Check and save an upload to a temporary file. Returns (path, display name)."""
    name = safe_filename(file.filename)
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED:
        raise UploadRejected("only PDF and Word (.docx) files are allowed")

    folder.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(suffix=suffix, dir=folder)  # random, unguessable name
    path = Path(tmp)
    size, head = 0, b""
    try:
        with os.fdopen(fd, "wb") as out:
            while chunk := file.file.read(CHUNK):
                head = head or chunk[:8]
                size += len(chunk)
                if size > max_bytes:
                    raise UploadRejected(
                        f"file is larger than {max_bytes // 1_000_000} MB", status=413
                    )
                out.write(chunk)
        if size == 0:
            raise UploadRejected("file is empty")
        if not head.startswith(ALLOWED[suffix]):
            raise UploadRejected("file content doesn't match its extension")
    except BaseException:
        path.unlink(missing_ok=True)  # never leave a half-written file behind
        raise
    return path, name
