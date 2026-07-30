"""OS-aware process sandbox helpers."""

from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass
from typing import Mapping


@dataclass
class RunLimits:
    time_limit_ms: int = 2000
    memory_limit_mb: int = 256


def _linux_preexec(memory_limit_mb: int, time_limit_ms: int):
    def _configure() -> None:
        import resource

        # CPU seconds (ceil)
        cpu_seconds = max(1, (time_limit_ms + 999) // 1000)
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        # Address space
        mem_bytes = memory_limit_mb * 1024 * 1024
        resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
        # No core dumps
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    return _configure


def restricted_env() -> dict[str, str]:
    env = {
        "PATH": os.environ.get("PATH", ""),
        "SYSTEMROOT": os.environ.get("SYSTEMROOT", ""),
        "LANG": "C.UTF-8",
        "LC_ALL": "C.UTF-8",
        "PYTHONIOENCODING": "utf-8",
        "PYTHONUNBUFFERED": "1",
        "TMP": os.environ.get("TMP", ""),
        "TEMP": os.environ.get("TEMP", ""),
    }
    # Drop potentially sensitive vars
    for key in ("DATABASE_URL", "JWT_SECRET_KEY", "ADMIN_PASSWORD"):
        env.pop(key, None)
    return {k: v for k, v in env.items() if v is not None}


def run_process(
    cmd: list[str],
    *,
    cwd: str,
    stdin_data: str = "",
    limits: RunLimits,
    env: Mapping[str, str] | None = None,
) -> tuple[int, str, str, str]:
    """
    Run a command under time limits.
    Returns (returncode, stdout, stderr, status_hint)
    status_hint: ok | timeout | memory | error
    """
    timeout_s = max(0.1, limits.time_limit_ms / 1000.0)
    kwargs: dict = {
        "cwd": cwd,
        "input": stdin_data.encode("utf-8", errors="replace"),
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
        "env": dict(env or restricted_env()),
        "shell": False,
    }
    if sys.platform != "win32":
        kwargs["preexec_fn"] = _linux_preexec(limits.memory_limit_mb, limits.time_limit_ms)

    try:
        completed = subprocess.run(cmd, timeout=timeout_s, **kwargs)
    except subprocess.TimeoutExpired as exc:
        stdout = (exc.stdout or b"").decode("utf-8", errors="replace")
        stderr = (exc.stderr or b"").decode("utf-8", errors="replace")
        return (-1, stdout, stderr, "timeout")
    except OSError as exc:
        return (-1, "", str(exc), "error")

    stdout = completed.stdout.decode("utf-8", errors="replace")
    stderr = completed.stderr.decode("utf-8", errors="replace")
    hint = "ok"
    # Linux often signals memory with return code 137 or SIGSEGV/SIGKILL
    if completed.returncode in (137, -9) or "MemoryError" in stderr:
        hint = "memory"
    elif completed.returncode != 0:
        hint = "error"
    return (completed.returncode, stdout, stderr, hint)
