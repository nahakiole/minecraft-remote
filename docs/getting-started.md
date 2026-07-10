# Getting started

## Requirements

- Minecraft Java Edition and Fabric Loader for the version listed in `gradle.properties`
- The matching JDK listed as `java_version` in `gradle.properties`
- Python 3.10 or newer
- [`uv`](https://docs.astral.sh/uv/) or `pip`

Check the repository's current target versions:

```sh
sed -n '/_version=/p' gradle.properties
```

On Windows, open `gradle.properties` in a text editor. Minecraft, Fabric Loader, the mod jar, and the Java toolchain need to agree with those values.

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

```sh
uv run python scripts/install_mod.py --minecraft-dir /path/to/custom/.minecraft
```

Normal locations are:

| Platform | Minecraft directory |
| --- | --- |
| Windows | `%APPDATA%\.minecraft` |
| macOS | `~/Library/Application Support/minecraft` |
| Linux | `~/.minecraft` |

The script installs into the `mods` subdirectory and replaces older `minecraft-remote` jars. Other mods are left alone.

Start Minecraft with the matching Fabric profile and open a single-player world. On first launch, the mod creates `config/minecraft-remote.json` and listens on `ws://127.0.0.1:8765` by default.

The Minecraft log should contain a line similar to:

```text
Minecraft Remote WebSocket server listening on ws://127.0.0.1:8765
```

## 2. Install the Python SDK

For development in this checkout:

```sh
uv sync
```

Or install the checkout in another virtual environment:

```sh
python -m pip install -e /path/to/minecraft-remote
```

You can also install the SDK from a tagged GitHub revision:

```sh
python -m pip install "git+https://github.com/nahakiole/minecraft-remote.git@v0.3.0"
```

!!! tip "Use the same interpreter to install and run"

    `uv run python` automatically uses the project environment. With `pip`, activate your virtual environment first or use `python -m pip` so installation and execution use the same Python.

## 3. Test the connection

Leave the single-player world open, then run:

```sh
uv run python examples/commands/ping.py
uv run python examples/inspect_state.py
```

A successful ping returns `{"ok": true}`. If the connection is refused, confirm that Minecraft is running with the mod, the world is open, and the port matches the client's `url`.

`ping()` only verifies the server. Confirm world access separately:

```sh
uv run python examples/commands/state.py
```

If ping works but state fails, open a single-player world. See [Troubleshooting](troubleshooting.md) for a diagnostic sequence.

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

## 5. Try observation before movement

Read-only examples are the safest way to learn response shapes:

```sh
uv run python examples/inspect_state.py
uv run python examples/commands/scan_blocks.py --radius 4
uv run python examples/commands/scan_entities.py --radius 12
uv run python examples/commands/inventory.py
```

Then try short movement in a flat test area:

```sh
uv run python examples/commands/look.py --yaw 30
uv run python examples/commands/walk_forward.py 2
```

Keep a hand near Escape. Opening the pause menu stops input commands.

## Connection options

Pass a different URL or timeout to the client when you changed the local configuration:

```python
mc = MinecraftRemote(url="ws://127.0.0.1:9000", timeout=5.0)
```

Do not expose the WebSocket server to an untrusted network. Commands can control the game and alter inventory or the world.

See [Configuration](reference/configuration.md) for every server option and the security implications of non-loopback binding.

## Next steps

- Learn the [architecture and blocking model](concepts/how-it-works.md).
- Study the exact [response data model](concepts/data-model.md).
- Write observation code with [Observe the world](guides/observing-world.md).
- Learn safe [movement and looking](guides/movement-looking.md).
- Start from a complete [example program](examples/index.md).
