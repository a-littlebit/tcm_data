from __future__ import annotations

import csv
import hashlib
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
BUILD_DIR = ROOT / "build" / "kg"


class BuildError(Exception):
    pass


def read_csv(relative_path: str) -> list[dict[str, str]]:
    path = DATA_DIR / relative_path
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict[str, object]], fieldnames: list[str]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "" if row.get(key) is None else row.get(key) for key in fieldnames})


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def split_list(value: str | None) -> list[str]:
    if value is None:
        return []
    return [item.strip() for item in str(value).replace("；", ";").split(";") if item.strip()]


def _git(*args: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
    except OSError:
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def git_commit() -> str:
    return _git("rev-parse", "HEAD") or "unknown"


def git_dirty() -> bool:
    output = _git("status", "--porcelain")
    if not output:
        return False
    return any(
        not line[3:].strip().startswith("build/") for line in output.splitlines()
    )


def replace_dir(tmp_dir: Path, target_dir: Path) -> None:
    tmp_dir = Path(tmp_dir)
    target_dir = Path(target_dir)
    if not tmp_dir.is_dir():
        raise BuildError(f"临时目录不存在: {tmp_dir}")

    target_dir.parent.mkdir(parents=True, exist_ok=True)
    backup = target_dir.with_name(target_dir.name + ".bak")
    if backup.exists():
        shutil.rmtree(backup)

    moved_old = False
    try:
        if target_dir.exists():
            target_dir.rename(backup)
            moved_old = True
        tmp_dir.rename(target_dir)
        if moved_old and backup.exists():
            shutil.rmtree(backup)
    except Exception:
        if moved_old and backup.exists() and not target_dir.exists():
            backup.rename(target_dir)
        raise
