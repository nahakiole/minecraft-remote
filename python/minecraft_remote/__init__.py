from importlib.metadata import PackageNotFoundError, version

from .client import (
    MinecraftRemote,
    MinecraftRemoteCommandError,
    MinecraftRemoteConnectionError,
    MinecraftRemoteError,
    MinecraftRemoteNavigationError,
    MinecraftRemotePauseError,
    MinecraftRemoteProtocolError,
    MinecraftRemoteTargetError,
    MinecraftRemoteTimeoutError,
    PlayerPosition,
)
from .models import Block, Entity, Position

try:
    __version__ = version("minecraft-remote")
except PackageNotFoundError:  # pragma: no cover - only possible from an unpackaged source tree
    __version__ = "0.0.0"

__all__ = [
    "Block",
    "Entity",
    "MinecraftRemote",
    "MinecraftRemoteCommandError",
    "MinecraftRemoteConnectionError",
    "MinecraftRemoteError",
    "MinecraftRemoteNavigationError",
    "MinecraftRemotePauseError",
    "MinecraftRemoteProtocolError",
    "MinecraftRemoteTargetError",
    "MinecraftRemoteTimeoutError",
    "PlayerPosition",
    "Position",
    "__version__",
]
