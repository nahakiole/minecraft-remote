from importlib.metadata import PackageNotFoundError, version

from .client import MinecraftRemote, MinecraftRemoteError, PlayerPosition

try:
    __version__ = version("minecraft-remote")
except PackageNotFoundError:  # pragma: no cover - only possible from an unpackaged source tree
    __version__ = "0.0.0"

__all__ = ["MinecraftRemote", "MinecraftRemoteError", "PlayerPosition", "__version__"]
