# The minecraft-remote command

The Python package provides a `minecraft-remote` command with three
subcommands: `install` puts the mod into Minecraft, [`new`](#create-a-starter-program)
creates a first program, and [`doctor`](#check-your-setup) checks that
everything is ready.

`install` downloads a prebuilt release asset and installs the Fabric mod; it
does not build Java source locally.

```sh
uv run minecraft-remote install
```

## Version selection

The default is deliberately conservative. The command reads the installed
Python package version and requests the release with the matching tag:

```text
Python SDK 0.9.3 -> GitHub release v0.9.3
```

For compatibility with the older `v0.3` tag, a package version ending in `.0`
also tries the shortened tag after the full tag is not found.

Choose another version only when you mean to:

GitHub's latest published, non-prerelease release:

```sh
uv run minecraft-remote install --latest
```

One exact release:

```sh
uv run minecraft-remote install --release v0.9.3
```

`--latest` can install a mod newer than the Python SDK. Prefer matching
versions unless the release notes say the protocol remains compatible.

## Minecraft folder

The default locations are:

| Platform | Minecraft folder |
| --- | --- |
| Windows | `%APPDATA%\.minecraft` |
| macOS | `~/Library/Application Support/minecraft` |
| Linux | `~/.minecraft` |

For Prism Launcher, MultiMC, or another custom instance, pass its Minecraft
folder:

```sh
uv run minecraft-remote install --minecraft-dir "/path/to/instance/.minecraft"
```

The command creates the `mods` subfolder when needed.

## What the installer changes

The installer:

1. queries GitHub's public release API;
2. selects the release ZIP for the current operating system;
3. refuses downloads larger than 100 MiB;
4. verifies the SHA-256 digest when GitHub supplies one;
5. requires exactly one runnable Minecraft Remote jar in the ZIP;
6. writes that jar into the `mods` folder; and
7. removes older `minecraft-remote*.jar` files from that folder.

It does not remove unrelated mods. Close Minecraft before replacing a loaded
mod jar.

## Errors

The command exits with status `1` and explains the problem when it cannot find
a matching release, download an asset, verify the archive, locate Minecraft,
or write to the mods folder. It does not silently fall back to an unrelated
release.

The manual ZIP installers remain available from the
[GitHub releases page](https://github.com/nahakiole/minecraft-remote/releases/latest).

## Create a starter program

The `new` subcommand writes a small working program into the folder you are
in, so you do not have to type the first lines yourself:

```sh
uv run minecraft-remote new
```

This creates `main.py`. To pick a different name, add it at the end:

```sh
uv run minecraft-remote new rocket.py
```

The program says hello in the chat, prints where you are, walks two blocks,
and turns right. To try it, open a single-player world in Minecraft, then run:

```sh
uv run main.py
```

Press Escape in Minecraft to stop the program.

The command never replaces a file that is already there. If `main.py` already
exists, it stops and tells you. Add `--force` only when you really want to
start over, because your old code will be gone:

```sh
uv run minecraft-remote new main.py --force
```

## Check your setup

When something does not work, ask the `doctor` subcommand to look at your
setup step by step:

```sh
uv run minecraft-remote doctor
```

It checks, in order:

1. which Python SDK version you have;
2. that your Minecraft folder exists;
3. that Fabric is installed in it;
4. that the Minecraft Remote mod is in the `mods` folder, and that its version
   matches the Python SDK;
5. that Minecraft answers;
6. that a world is open; and
7. whether the game is paused.

Each line starts with `OK`, `PROBLEM`, or `SKIPPED`. A check is skipped when an
earlier check already failed. Every `PROBLEM` comes with a `Try this:` line
that says what to do. Fix the first problem, then run `doctor` again.

Here is what it looks like when Minecraft is not running yet:

```text
Checking your Minecraft Remote setup...
OK       Python SDK: version 0.9.3
OK       Minecraft folder: /Users/alex/Library/Application Support/minecraft
OK       Fabric: fabric-loader-0.19.3-26.2
OK       Minecraft Remote mod: minecraft-remote-0.9.3.jar
PROBLEM  Connection: Minecraft did not answer at ws://127.0.0.1:8765
         Try this: Start Minecraft with the Fabric profile and open a single-player world.
SKIPPED  World: no connection
SKIPPED  Game paused: no world

1 thing(s) to fix. Start with the first PROBLEM above.
```

And here it is when everything is ready:

```text
Checking your Minecraft Remote setup...
OK       Python SDK: version 0.9.3
OK       Minecraft folder: /Users/alex/Library/Application Support/minecraft
OK       Fabric: fabric-loader-0.19.3-26.2
OK       Minecraft Remote mod: minecraft-remote-0.9.3.jar
OK       Connection: Minecraft answered at ws://127.0.0.1:8765
OK       World: a world is open
OK       Game paused: yes, the pause menu is open
         Note: Programs that move the player should call mc.resume_game() first.

Everything looks good. Try: uv run main.py
```

A paused game is not a problem. It only means a program that moves the player
should call `mc.resume_game()` first, like the starter program does.

`doctor` uses the same Minecraft folder as `install`. For a custom launcher
folder, or if the mod listens somewhere else, pass the same options:

```sh
uv run minecraft-remote doctor --minecraft-dir "/path/to/instance/.minecraft"
```

```sh
uv run minecraft-remote doctor --url ws://127.0.0.1:8765
```

The command exits with status `0` when there are no problems and `1`
otherwise.
