from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from . import __version__
from . import doctor
from .installer import ModInstallError, install_mod
from .starter import DEFAULT_FILENAME, StarterExistsError, write_starter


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
        help="install an explicit release tag, for example v0.8.0",
    )

    new = commands.add_parser("new", help="create a starter Python program in this folder")
    new.add_argument(
        "filename",
        nargs="?",
        default=DEFAULT_FILENAME,
        help=f"name of the program file (default: {DEFAULT_FILENAME})",
    )
    new.add_argument("--force", action="store_true", help="replace the file if it already exists")

    check = commands.add_parser("doctor", help="check that Minecraft, Fabric, and the mod are ready")
    check.add_argument(
        "--minecraft-dir",
        type=Path,
        help="custom Minecraft folder; defaults to the normal folder for this operating system",
    )
    check.add_argument(
        "--url",
        default=doctor.DEFAULT_URL,
        help=f"address of the mod (default: {doctor.DEFAULT_URL})",
    )
    return root


def run_new(filename: str, force: bool) -> int:
    path = Path(filename)
    try:
        result = write_starter(path, force=force)
    except StarterExistsError as error:
        print(f"{error} I did not change it.")
        print("Pick another name, for example: uv run minecraft-remote new my_program.py")
        print(f"Or replace it: uv run minecraft-remote new {filename} --force")
        return 1
    except OSError as error:
        print(f"I could not write {path}: {error.strerror or error}")
        return 1

    action = "Replaced" if result.overwritten else "Created"
    print(f"{action} {path}.")
    print(f"Next: open a single-player world in Minecraft, then run: uv run {filename}")
    print("Press Escape in Minecraft to stop the program.")
    return 0


def run_doctor(minecraft_dir: Path | None, url: str) -> int:
    print("Checking your Minecraft Remote setup...")
    results = doctor.run_checks(__version__, minecraft_dir=minecraft_dir, url=url)
    for result in results:
        for line in doctor.format_result(result):
            print(line)
    print()
    print(doctor.summary(results))
    return 1 if any(result.is_problem for result in results) else 0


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

    if arguments.command == "new":
        return run_new(arguments.filename, arguments.force)
    if arguments.command == "doctor":
        return run_doctor(arguments.minecraft_dir, arguments.url)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
