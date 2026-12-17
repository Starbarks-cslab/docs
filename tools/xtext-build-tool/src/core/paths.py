from __future__ import annotations

import os
from pathlib import Path

METAMODELS_DIR_NAME = "02_metamodels"
MODELS_DIR_NAME = "03_models"
TOOLS_DIR_NAME = "tools"

#: Environment overrides.
ENV_HOME = "CORE_HOME"  # project root
ENV_MODEL_ROOT = "USECASE_MODEL_ROOT"  # where cross-file references are searched
ENV_METAMODELS_DIR = "RAMDE_METAMODELS_DIR"

_metamodels_dir: Path | None = None


def project_root() -> Path:
    env = os.environ.get(ENV_HOME)
    if env:
        return Path(env).resolve()
    for candidate in Path(__file__).resolve().parents:
        if (candidate / "pyproject.toml").is_file() and (candidate / TOOLS_DIR_NAME).is_dir():
            return candidate
    raise RuntimeError(
        f"Cannot locate the project root (no project with a '{TOOLS_DIR_NAME}' folder above "
        f"{__file__}). Install with 'pip install -e .' or set {ENV_HOME}."
    )


def metamodels_dir() -> Path:
    if _metamodels_dir is not None:
        return _metamodels_dir
    env = os.environ.get(ENV_METAMODELS_DIR)
    if env:
        return Path(env).resolve()
    return project_root() / METAMODELS_DIR_NAME


def set_metamodels_dir(directory: Path | None) -> None:
    global _metamodels_dir
    _metamodels_dir = directory.resolve() if directory is not None else None


def models_dir() -> Path:
    return project_root() / MODELS_DIR_NAME


def tools_dir() -> Path:
    return project_root() / TOOLS_DIR_NAME


def generated_dir() -> Path:
    """Shared output folder for generated models, documents and simulators."""
    return project_root() / "generated"


def output_base(out_dir: Path, relative: Path | str) -> Path:
    """Group tool-managed outputs while preserving custom output layouts."""
    if out_dir.resolve() == generated_dir().resolve():
        category = {
            ".protocol": "protocols",
            ".rest": "protocols",
            ".requirements": "requirements",
            ".usecase": "use-cases",
            ".state": "state-machines",
        }.get(Path(relative).suffix, "models")
        out_dir = out_dir / category
    return out_dir / relative


def diagram_base(base: Path, suffix: str) -> Path:
    if suffix.endswith("_grammar"):
        root = generated_dir().resolve()
        resolved = base.resolve()
        if resolved.is_relative_to(root / "models"):
            base = root / "metamodels" / resolved.relative_to(root / "models")
        return base.with_name(suffix.lstrip("."))
    if not suffix:
        stem = base.stem.lower()
        if base.suffix == ".system":
            return base.with_name(f"system_{stem}")
        if base.suffix == ".domain":
            return base.with_name(f"server_{stem.removesuffix('system') or stem}")
    return Path(f"{base}{suffix}")


def workspace_files(model_file: str | os.PathLike | None, pattern: str) -> list[Path]:
    """Files matching ``pattern`` (e.g. ``"*.requirements"``) that ``model_file`` may refer to.

    This plays the role of the Eclipse workspace / Xtext global index:

    * ``$USECASE_MODEL_ROOT`` if set, else the closest ancestor folder named
      ``03_models`` -> searched **recursively**;
    * otherwise only the folder of the model file itself (or the CWD for models
      parsed from a string) -> **not** recursive, so a stray model in e.g. a home
      directory never triggers a crawl of the whole disk.
    """
    env = os.environ.get(ENV_MODEL_ROOT)
    if env:
        return sorted(Path(env).resolve().rglob(pattern))
    if not model_file:
        return sorted(Path.cwd().glob(pattern))
    start = Path(model_file).resolve().parent
    for candidate in (start, *start.parents):
        if candidate.name == MODELS_DIR_NAME:
            return sorted(candidate.rglob(pattern))
    return sorted(start.glob(pattern))
