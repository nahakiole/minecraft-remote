# Configuration

The mod creates `minecraft-remote.json` in Fabric's Minecraft configuration directory on first launch.

```json
{
  "enabled": true,
  "host": "127.0.0.1",
  "port": 8765,
  "allowNonLocalClients": false
}
```

Restart Minecraft after changing the file.

## Options

| Setting | Default | Meaning |
| --- | --- | --- |
| `enabled` | `true` | Start the WebSocket server when the client loads |
| `host` | `127.0.0.1` | Interface/address on which the server binds |
| `port` | `8765` | TCP port used by the WebSocket server |
| `allowNonLocalClients` | `false` | Accept connections whose remote address is not loopback |

Missing fields use their defaults. If the file cannot be read or contains invalid values, the mod logs a warning and uses all defaults for that launch.

## Match the Python URL

When you change the port, pass the same URL to the SDK:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote(url="ws://127.0.0.1:9000") as mc:
        print(mc.ping())


if __name__ == "__main__":
    main()
```

For a reusable project, keep the URL outside source code:

```python
import os

from minecraft_remote import MinecraftRemote


url = os.environ.get("MINECRAFT_REMOTE_URL", "ws://127.0.0.1:8765")


def main() -> None:
    with MinecraftRemote(url=url, timeout=5.0) as mc:
        print(mc.ping())


if __name__ == "__main__":
    main()
```

```sh
MINECRAFT_REMOTE_URL=ws://127.0.0.1:9000 uv run python bot.py
```

## Network safety

The default is deliberately local. A client that can reach the server can send movement, interaction, and inventory commands.

!!! danger "Do not expose the API casually"

    Setting `host` to `0.0.0.0` and `allowNonLocalClients` to `true` exposes an unauthenticated control interface. There is no built-in TLS, password, user authorization, or per-command permission system.

If you need access from another process, prefer running that process on the same machine. If remote access is unavoidable, put a separately secured tunnel or authenticated proxy in front of the loopback service rather than exposing it directly.

## Multiple clients

The server can accept multiple WebSocket connections, but Minecraft is one
shared state machine. Independent scripts can issue conflicting key, camera,
and inventory commands. Disconnecting any client releases all managed keys as
a safety measure, which can also interrupt another controller. Run one
controlling automation at a time unless you have designed explicit
coordination.

## Disable the mod temporarily

Set:

```json
{"enabled": false}
```

The Fabric mod still loads, but it does not start the WebSocket server. Re-enable it and restart Minecraft before running Python examples.
