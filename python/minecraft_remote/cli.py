from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from .installer import ModInstallError, install_mod


def parser() -> argparse.ArgumentParser:
    """Build the Minecraft Remote command-line parser."""

    root = argparse.ArgumentParser(
        prog="minecraft-remote",
        description="Set up and use Minecraft Remote.",
    )
    root.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = root.add_subparsers(dest="command", required=True)

    install = commands.add_parser(
        "install",
        aliases=["install-mod"],
        help="download and install the prebuilt Fabric mod",
    )
    install.add_argument(
        "--minecraft-dir",
        type=Path,
        help="custom Minecraft folder; defaults to the normal folder for this operating system",
    )
    release = install.add_mutually_exclusive_group()
    release.add_argument(
        "--latest",
        action="store_true",
        help="install GitHub's latest release even when it differs from this SDK version",
    )
    release.add_argument(
        "--release",
        metavar="TAG",
        help="install an explicit release tag, for example v0.6.0",
    )
    return root


def main(argv: Sequence[str] | None = None) -> int:
    """Run the Minecraft Remote command-line interface."""

    arguments = parser().parse_args(argv)
    if arguments.command in {"install", "install-mod"}:
        selection = "the latest release" if arguments.latest else arguments.release or f"SDK {__version__}"
        print(f"Finding the prebuilt mod for {selection}...")
        try:
            result = install_mod(
                __version__,
                minecraft_dir=arguments.minecraft_dir,
                latest=arguments.latest,
                release_tag=arguments.release,
            )
        except ModInstallError as error:
            print(f"Minecraft Remote was not installed: {error}", file=sys.stderr)
            return 1

        print(f"Downloaded {result.asset_name} from release {result.release_tag}.")
        print(f"Installed {result.jar_path.name} to {result.jar_path.parent}.")
        if result.removed_jars:
            print(f"Removed {len(result.removed_jars)} older Minecraft Remote mod file(s).")
        print("Next: start Minecraft with its Fabric profile and open a single-player world.")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
