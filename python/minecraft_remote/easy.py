"""The short way to write a first Minecraft Remote program.

Import ``mc`` and start giving commands. No ``main()`` function and no
``with`` block are needed::

    from minecraft_remote.easy import mc

    mc.resume_game()
    mc.chat("Hello from Python!")
    mc.walk_forward(3)

``mc`` is an ordinary :class:`~minecraft_remote.MinecraftRemote` client. It
connects to Minecraft the first time you use it. When the program ends, it
lets go of every key and closes the connection for you.

If Minecraft cannot do something, easy mode prints a short message instead of a long
Python traceback. Set the environment variable ``MINECRAFT_REMOTE_TRACEBACK=1``
to see the full traceback again.

Larger programs, and anything you want to test or import from another file,
should use ``with MinecraftRemote() as mc:`` inside a ``main()`` function.
"""

from __future__ import annotations

import atexit
import os
import sys
import traceback
from types import TracebackType

from .client import MinecraftRemote, MinecraftRemoteError, MinecraftRemotePauseError

__all__ = ["mc"]

mc = MinecraftRemote()
"""The shared client. It connects on first use."""


def _finish() -> None:
    """Release held keys and close the connection when the program ends."""

    if mc._ws is None:
        return
    try:
        mc.release_all()
    except Exception:
        pass
    try:
        mc.close()
    except Exception:
        pass


def _script_line(tb: TracebackType | None) -> str:
    """Describe the last line of the user's own program in a traceback."""

    package_dir = os.path.dirname(os.path.abspath(__file__))
    for frame in reversed(traceback.extract_tb(tb)):
        if not os.path.abspath(frame.filename).startswith(package_dir):
            location = f"line {frame.lineno} of {os.path.basename(frame.filename)}"
            return f"{location}:\n    {frame.line}" if frame.line else location
    return ""


def _friendly_excepthook(
    exc_type: type[BaseException],
    exc: BaseException,
    tb: TracebackType | None,
) -> None:
    wants_traceback = os.environ.get("MINECRAFT_REMOTE_TRACEBACK", "").lower() in {"1", "true", "yes", "on"}
    if wants_traceback or not isinstance(exc, MinecraftRemoteError):
        _previous_excepthook(exc_type, exc, tb)
        return

    if isinstance(exc, MinecraftRemotePauseError):
        print("Stopped: the pause menu is open in Minecraft.", file=sys.stderr)
        return

    where = _script_line(tb)
    print("", file=sys.stderr)
    print("Your program stopped. Here is what went wrong:", file=sys.stderr)
    if where:
        print(f"It happened at {where}", file=sys.stderr)
    message = getattr(exc, "message", None) or str(exc)
    print(f"{exc_type.__name__}: {message}", file=sys.stderr)


_previous_excepthook = sys.excepthook
sys.excepthook = _friendly_excepthook
atexit.register(_finish)
