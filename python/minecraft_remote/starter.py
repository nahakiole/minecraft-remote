from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

DEFAULT_FILENAME = "main.py"

STARTER_PROGRAM = '''from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Hello from Python!")
print("You are at", mc.player_position)
mc.walk_forward(2)
mc.turn_right()
'''


class StarterExistsError(RuntimeError):
    """Raised when the starter file already exists and overwriting was not requested."""


@dataclass(frozen=True)
class StarterResult:
    path: Path
    overwritten: bool


def write_starter(path: Path, *, force: bool = False) -> StarterResult:
    """Write the starter program to ``path``.

    Refuses to replace an existing file unless ``force`` is true, and never
    replaces a folder.
    """

    if path.is_dir():
        raise StarterExistsError(f"{path} is a folder, not a file.")
    existed = path.exists()
    if existed and not force:
        raise StarterExistsError(f"{path} already exists.")
    path.write_text(STARTER_PROGRAM, encoding="utf-8")
    return StarterResult(path=path, overwritten=existed)
