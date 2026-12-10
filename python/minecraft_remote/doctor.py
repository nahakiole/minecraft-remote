from __future__ import annotations

import re
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any, Callable

from .client import MinecraftRemote, MinecraftRemoteCommandError, MinecraftRemoteError
from .installer import ModInstallError, default_minecraft_dir

OK = "OK"
PROBLEM = "PROBLEM"
SKIPPED = "SKIPPED"

DEFAULT_URL: str = next(field.default for field in fields(MinecraftRemote) if field.name == "url")
CONNECT_TIMEOUT = 3.0
FABRIC_INSTALLER_URL = "https://fabricmc.net/use/installer/"
INSTALL_HINT = "Run: uv run minecraft-remote install"
OPEN_WORLD_HINT = "Open a single-player world in Minecraft, then run this check again."

# Same pattern installer.install_jar uses to find older Minecraft Remote jars.
MOD_JAR_GLOB = "minecraft-remote*.jar"
_JAR_VERSION = re.compile(r"^minecraft-remote-(\d+(?:\.\d+)*)")


@dataclass(frozen=True)
class CheckResult:
    """The outcome of one setup check."""

    name: str
    status: str
    detail: str
    hint: str | None = None

    @property
    def is_problem(self) -> bool:
        return self.status == PROBLEM


def check_sdk(sdk_version: str) -> CheckResult:
    return CheckResult("Python SDK", OK, f"version {sdk_version}")


def check_minecraft_folder(minecraft_dir: Path | None) -> tuple[CheckResult, Path | None]:
    """Find the Minecraft folder. Returns the folder only when it exists."""

    name = "Minecraft folder"
    custom_hint = "Add --minecraft-dir \"/path/to/.minecraft\" with your launcher's Minecraft folder."
    if minecraft_dir is None:
        try:
            minecraft_dir = default_minecraft_dir()
        except ModInstallError:
            return CheckResult(name, PROBLEM, "could not work out where Minecraft lives", custom_hint), None
    folder = minecraft_dir.expanduser()
    if not folder.is_dir():
        return (
            CheckResult(
                name,
                PROBLEM,
                f"not found at {folder}",
                "Start Minecraft once, or " + custom_hint[0].lower() + custom_hint[1:],
            ),
            None,
        )
    return CheckResult(name, OK, str(folder)), folder


def check_fabric(minecraft_dir: Path | None) -> CheckResult:
    name = "Fabric"
    if minecraft_dir is None:
        return CheckResult(name, SKIPPED, "no Minecraft folder")
    versions = minecraft_dir / "versions"
    found = sorted(
        entry.name
        for entry in (versions.iterdir() if versions.is_dir() else ())
        if entry.is_dir() and "fabric-loader" in entry.name
    )
    if not found:
        return CheckResult(
            name,
            PROBLEM,
            "not installed",
            f"Install Fabric with the Fabric Installer: {FABRIC_INSTALLER_URL}",
        )
    return CheckResult(name, OK, found[-1])


def jar_version(filename: str) -> str | None:
    """Read the version from a jar name like ``minecraft-remote-0.7.3.jar``."""

    match = _JAR_VERSION.match(filename)
    return match.group(1) if match else None


def _same_version(first: str, second: str) -> bool:
    def parts(version: str) -> list[str]:
        numbers = version.split("+", 1)[0].split("-", 1)[0].split(".")
        while len(numbers) > 1 and numbers[-1] == "0":
            numbers.pop()
        return numbers

    return parts(first) == parts(second)


def check_mod_jar(minecraft_dir: Path | None, sdk_version: str) -> CheckResult:
    name = "Minecraft Remote mod"
    if minecraft_dir is None:
        return CheckResult(name, SKIPPED, "no Minecraft folder")
    mods = minecraft_dir / "mods"
    jars = sorted(path.name for path in mods.glob(MOD_JAR_GLOB)) if mods.is_dir() else []
    if not jars:
        return CheckResult(name, PROBLEM, f"not found in {mods}", INSTALL_HINT)
    if len(jars) > 1:
        return CheckResult(name, PROBLEM, f"{len(jars)} copies in mods: {', '.join(jars)}", INSTALL_HINT)
    jar = jars[0]
    version = jar_version(jar)
    if version is not None and not _same_version(version, sdk_version):
        return CheckResult(
            name,
            PROBLEM,
            f"{jar} is version {version}, but the Python SDK is {sdk_version}",
            INSTALL_HINT,
        )
    return CheckResult(name, OK, jar)


def check_connection(client: MinecraftRemote) -> CheckResult:
    """Connect and ping. Leaves the client connected on success."""

    name = "Connection"
    try:
        client.connect()
        client.ping()
    except (MinecraftRemoteError, OSError):
        return CheckResult(
            name,
            PROBLEM,
            f"Minecraft did not answer at {client.url}",
            "Start Minecraft with the Fabric profile and open a single-player world.",
        )
    return CheckResult(name, OK, f"Minecraft answered at {client.url}")


def check_world(client: MinecraftRemote, connected: bool) -> tuple[CheckResult, dict[str, Any] | None]:
    name = "World"
    if not connected:
        return CheckResult(name, SKIPPED, "no connection"), None
    try:
        state = client.state()
    except MinecraftRemoteCommandError:
        return CheckResult(name, PROBLEM, "no world is open", OPEN_WORLD_HINT), None
    except (MinecraftRemoteError, OSError):
        return CheckResult(name, PROBLEM, "Minecraft stopped answering", OPEN_WORLD_HINT), None
    return CheckResult(name, OK, "a world is open"), state


def check_paused(state: dict[str, Any] | None) -> CheckResult:
    name = "Game paused"
    if state is None:
        return CheckResult(name, SKIPPED, "no world")
    if state.get("pause_screen"):
        return CheckResult(
            name,
            OK,
            "yes, the pause menu is open",
            "Programs that move the player should call mc.resume_game() first.",
        )
    return CheckResult(name, OK, "no")


def run_checks(
    sdk_version: str,
    *,
    minecraft_dir: Path | None = None,
    url: str = DEFAULT_URL,
    client_factory: Callable[..., MinecraftRemote] = MinecraftRemote,
) -> list[CheckResult]:
    """Run every check in order and return the results."""

    results = [check_sdk(sdk_version)]
    folder_result, folder = check_minecraft_folder(minecraft_dir)
    results += [folder_result, check_fabric(folder), check_mod_jar(folder, sdk_version)]

    client = client_factory(url=url, timeout=CONNECT_TIMEOUT)
    try:
        connection = check_connection(client)
        world, state = check_world(client, connected=connection.status == OK)
        results += [connection, world, check_paused(state)]
    finally:
        try:
            client.close()
        except Exception:
            pass
    return results


def format_result(result: CheckResult) -> list[str]:
    lines = [f"{result.status:<8} {result.name}: {result.detail}"]
    if result.hint:
        label = "Try this:" if result.is_problem else "Note:"
        lines.append(f"         {label} {result.hint}")
    return lines


def summary(results: list[CheckResult]) -> str:
    problems = sum(result.is_problem for result in results)
    if not problems:
        return "Everything looks good. Try: uv run main.py"
    return f"{problems} thing(s) to fix. Start with the first PROBLEM above."
