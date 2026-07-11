# Mod installer command

The Python distribution provides a `minecraft-remote` command. Its `install`
subcommand downloads a prebuilt release asset and installs the Fabric mod; it
does not build Java source locally.

```sh
uv run minecraft-remote install
```

## Version selection

The default is deliberately conservative. The command reads the installed
Python package version and requests the release with the matching tag:

```text
Python SDK 0.7.1 -> GitHub release v0.7.1
```

For compatibility with the older `v0.3` tag, a package version ending in `.0`
also tries the shortened tag after the full tag is not found.

Choose another version only when you mean to:

```sh
# GitHub's latest published, non-prerelease release
uv run minecraft-remote install --latest

# One exact release
uv run minecraft-remote install --release v0.7.1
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
