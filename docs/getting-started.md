# Getting started

## Requirements

- Minecraft Java Edition and Fabric Loader for the version listed in `gradle.properties`
- The matching JDK listed as `java_version` in `gradle.properties`
- Python 3.10 or newer
- [`uv`](https://docs.astral.sh/uv/) or `pip`

## 1. Build and install the mod

Clone the repository and run the platform helper from its root:

=== "macOS or Linux"

    ```sh
    scripts/build.sh
    uv run python scripts/install_mod.py --skip-build
    ```

=== "Windows PowerShell"

    ```powershell
    scripts\build.ps1
    uv run python scripts\install_mod.py --skip-build
    ```

The installer copies the newest built mod jar into the normal Minecraft `mods` directory. You can pass `--minecraft-dir` when your launcher uses a custom location.

Start Minecraft with the matching Fabric profile and open a single-player world. On first launch, the mod creates `config/minecraft-remote.json` and listens on `ws://127.0.0.1:8765` by default.

## 2. Install the Python SDK

For development in this checkout:

```sh
uv sync
```

Or install the checkout in another virtual environment:

```sh
python -m pip install -e /path/to/minecraft-remote
```

## 3. Test the connection

Leave the single-player world open, then run:

```sh
uv run python examples/commands/ping.py
uv run python examples/inspect_state.py
```

A successful ping returns `{"ok": true}`. If the connection is refused, confirm that Minecraft is running with the mod, the world is open, and the port matches the client's `url`.

## 4. Write a first script

Create a file outside the package named `hello_minecraft.py`:

```python
from pprint import pprint

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        mc.chat("Python connected")
        pprint(mc.state())


if __name__ == "__main__":
    main()
```

Run it with the same environment that contains the SDK:

```sh
uv run python hello_minecraft.py
```

`resume_game()` focuses Minecraft and closes an existing single-player pause menu. After that, opening the pause menu is a stop signal: input commands fail and the mod releases held movement keys.

## Connection options

Pass a different URL or timeout to the client when you changed the local configuration:

```python
mc = MinecraftRemote(url="ws://127.0.0.1:9000", timeout=5.0)
```

Do not expose the WebSocket server to an untrusted network. Commands can control the game and alter inventory or the world.
