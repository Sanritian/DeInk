"""Shared JSON storage primitives: cross-process locking, atomic writes and corruption handling."""

import contextlib
import json
import os
import shutil
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Iterator


PROCESS_LOCK = threading.RLock()
_NESTING = threading.local()

LOCK_FILE_NAME = ".json.lock"


class CorruptDataError(RuntimeError):
    """Raised when a critical JSON data file cannot be parsed."""


def default_lock_path() -> Path:
    from .config import settings

    return Path(settings.data_dir) / LOCK_FILE_NAME


def lock_path_for(data_dir: Path | str) -> Path:
    return Path(data_dir) / LOCK_FILE_NAME


def _current_depth() -> int:
    return int(getattr(_NESTING, "depth", 0))


def _set_depth(value: int) -> None:
    _NESTING.depth = value


@contextlib.contextmanager
def locked(lock_path: Path | str | None = None) -> Iterator[None]:
    """Reentrant process + cross-process lock.

    The in-process RLock serializes threads; the fcntl.flock on the lock file
    serializes processes (including CLI invocations). Nested acquisitions in the
    same thread only take/release the flock at the outermost level.
    """
    path = Path(lock_path) if lock_path is not None else default_lock_path()
    with PROCESS_LOCK:
        depth = _current_depth()
        handle = None
        try:
            if depth == 0:
                path.parent.mkdir(parents=True, exist_ok=True)
                handle = open(path, "a+b")
                try:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
                except Exception:
                    handle.close()
                    raise
            _set_depth(depth + 1)
            try:
                yield
            finally:
                _set_depth(depth)
                if depth == 0 and handle is not None:
                    try:
                        import fcntl

                        fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
                    finally:
                        handle.close()
        except BaseException:
            # If acquisition failed before incrementing depth, nothing to undo.
            if _current_depth() > depth and depth == 0 and handle is not None:
                try:
                    handle.close()
                except Exception:
                    pass
            raise


def backup_corrupt_file(path: Path) -> Path | None:
    """Copy a corrupt data file next to itself; never moves the original."""
    try:
        if not path.exists():
            return None
        stamp = int(time.time())
        backup = path.with_name(f"{path.name}.corrupt-{stamp}")
        counter = 1
        while backup.exists():
            backup = path.with_name(f"{path.name}.corrupt-{stamp}-{counter}")
            counter += 1
        shutil.copy2(path, backup)
        try:
            os.chmod(backup, 0o600)
        except OSError:
            pass
        return backup
    except OSError:
        return None


def atomic_write_bytes(path: Path | str, data: bytes, mode: int = 0o600) -> None:
    """Write bytes atomically using mkstemp + fchmod + fsync + os.replace."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    temp_path = Path(temp_name)
    try:
        try:
            os.fchmod(fd, mode)
        except OSError:
            os.chmod(temp_path, mode)
        with os.fdopen(fd, "wb") as handle:
            fd = -1
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, target)
    except BaseException:
        if fd != -1:
            try:
                os.close(fd)
            except OSError:
                pass
        try:
            temp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def atomic_write_text(path: Path | str, text: str, mode: int = 0o600) -> None:
    atomic_write_bytes(path, text.encode("utf-8"), mode=mode)


def atomic_write_json(path: Path | str, data: Any, mode: int = 0o600) -> None:
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    atomic_write_bytes(path, text.encode("utf-8"), mode=mode)


def read_json_strict(path: Path | str) -> Any:
    """Read JSON or raise; corrupt files are copied aside but never returned as defaults."""
    target = Path(path)
    try:
        text = target.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise
    except (OSError, UnicodeDecodeError) as exc:
        backup_corrupt_file(target)
        raise CorruptDataError(f"数据文件读取失败：{target.name}") from exc
    try:
        return json.loads(text)
    except Exception as exc:
        backup_corrupt_file(target)
        raise CorruptDataError(f"数据文件损坏：{target.name}") from exc


def read_json_lenient(path: Path | str, default_factory: Callable[[], Any] | Any) -> Any:
    """Read rebuildable data (logs/usage); corrupt files are copied aside and replaced by default."""
    target = Path(path)
    if not target.exists():
        return default_factory() if callable(default_factory) else default_factory
    try:
        return read_json_strict(target)
    except FileNotFoundError:
        return default_factory() if callable(default_factory) else default_factory
    except CorruptDataError:
        return default_factory() if callable(default_factory) else default_factory
