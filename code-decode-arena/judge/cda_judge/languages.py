"""Language compile/run configurations."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class LanguageSpec:
    name: str
    source_filename: str
    compile_cmd: list[str] | None
    run_cmd: list[str]


def build_language_spec(
    language: str,
    workdir: Path,
    *,
    python_bin: str = "python",
    gpp_bin: str = "g++",
    javac_bin: str = "javac",
    java_bin: str = "java",
) -> LanguageSpec:
    lang = language.lower().strip()
    if lang in ("python", "py"):
        src = workdir / "main.py"
        return LanguageSpec(
            name="python",
            source_filename=src.name,
            compile_cmd=None,
            run_cmd=[python_bin, str(src)],
        )
    if lang in ("cpp", "c++", "cplusplus"):
        src = workdir / "main.cpp"
        exe = workdir / ("main.exe" if __import__("sys").platform == "win32" else "main")
        return LanguageSpec(
            name="cpp",
            source_filename=src.name,
            compile_cmd=[gpp_bin, "-O2", "-std=c++17", str(src), "-o", str(exe)],
            run_cmd=[str(exe)],
        )
    if lang in ("java",):
        src = workdir / "Main.java"
        return LanguageSpec(
            name="java",
            source_filename=src.name,
            compile_cmd=[javac_bin, str(src)],
            run_cmd=[java_bin, "-cp", str(workdir), "Main"],
        )
    raise ValueError(f"Unsupported language: {language}")
