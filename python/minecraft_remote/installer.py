from __future__ import annotations

import hashlib
import hmac
import io
import json
import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile


REPOSITORY = "nahakiole/minecraft-remote"
API_ROOT = f"https://api.github.com/repos/{REPOSITORY}/releases"
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024


class ModInstallError(RuntimeError):
    """Raised when a release cannot be downloaded or installed safely."""


@dataclass(frozen=True)
class InstallResult:
    """Information about a completed mod installation."""

    release_tag: str
    asset_name: str
    jar_path: Path
    removed_jars: tuple[Path, ...]


def default_minecraft_dir(
    *,
    system: str | None = None,
    home: Path | None = None,
    environ: dict[str, str] | None = None,
) -> Path:
    """Return the standard Minecraft directory for the current platform."""

    system = system or platform.system()
    home = home or Path.home()
    if environ is None:
        environ = os.environ
    if system == "Windows":
        appdata = environ.get("APPDATA")
        if not appdata:
            raise ModInstallError(
                "APPDATA is not set. Pass --minecraft-dir with your launcher's Minecraft folder."
            )
        return Path(appdata) / ".minecraft"
    if system == "Darwin":
        return home / "Library" / "Application Support" / "minecraft"
    return home / ".minecraft"


def release_tag_candidates(package_version: str) -> tuple[str, ...]:
    """Return full and trailing-zero-shortened tags for older releases."""

    public_version = package_version.split("+", 1)[0].split("-", 1)[0]
    parts = public_version.split(".")
    if not parts or any(not part.isdigit() for part in parts):
        raise ModInstallError(f"Cannot turn package version {package_version!r} into a release tag.")

    tags = [f"v{'.'.join(parts)}"]
    while len(parts) > 2 and parts[-1] == "0":
        parts.pop()
        tags.append(f"v{'.'.join(parts)}")
    return tuple(tags)


def _read_url(url: str) -> bytes:
    request = Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "minecraft-remote-installer",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    try:
        with urlopen(request, timeout=30) as response:
            content_length = response.headers.get("Content-Length")
            if content_length and int(content_length) > MAX_DOWNLOAD_BYTES:
                raise ModInstallError("The release download is unexpectedly large; installation stopped.")
            data = response.read(MAX_DOWNLOAD_BYTES + 1)
    except HTTPError:
        raise
    except (OSError, URLError) as error:
        raise ModInstallError(f"Could not download {url}: {error}") from error

    if len(data) > MAX_DOWNLOAD_BYTES:
        raise ModInstallError("The release download is unexpectedly large; installation stopped.")
    return data


def _release_json(url: str) -> dict[str, Any]:
    try:
        payload = json.loads(_read_url(url))
    except json.JSONDecodeError as error:
        raise ModInstallError("GitHub returned release information that was not valid JSON.") from error
    if not isinstance(payload, dict):
        raise ModInstallError("GitHub returned an unexpected release response.")
    return payload


def resolve_release(
    package_version: str,
    *,
    latest: bool = False,
    release_tag: str | None = None,
) -> dict[str, Any]:
    """Resolve the requested GitHub release without silently changing versions."""

    if latest:
        urls = [f"{API_ROOT}/latest"]
    elif release_tag:
        urls = [f"{API_ROOT}/tags/{quote(release_tag, safe='')}"]
    else:
        urls = [
            f"{API_ROOT}/tags/{quote(tag, safe='')}"
            for tag in release_tag_candidates(package_version)
        ]

    for url in urls:
        try:
            return _release_json(url)
        except HTTPError as error:
            if error.code == 404:
                continue
            raise ModInstallError(f"GitHub could not provide release information: HTTP {error.code}.") from error

    expected = release_tag or ", ".join(release_tag_candidates(package_version))
    raise ModInstallError(
        f"No published release matched {expected}. "
        "Use --latest only if you intentionally want a different mod version."
    )


def select_release_asset(release: dict[str, Any], *, system: str | None = None) -> dict[str, Any]:
    """Choose the release ZIP built for the current operating system."""

    system = system or platform.system()
    suffixes = {
        "Windows": "windows-latest.zip",
        "Darwin": "macos-latest.zip",
        "Linux": "ubuntu-latest.zip",
    }
    wanted_suffix = suffixes.get(system)
    if not wanted_suffix:
        raise ModInstallError(f"Automatic mod installation is not supported on {system}.")

    assets = release.get("assets")
    if not isinstance(assets, list):
        raise ModInstallError("The GitHub release has no downloadable assets.")

    for asset in assets:
        if isinstance(asset, dict) and str(asset.get("name", "")).endswith(wanted_suffix):
            if asset.get("browser_download_url"):
                return asset

    raise ModInstallError(
        f"The release has no {wanted_suffix} package. Visit its GitHub release page for details."
    )


def _verify_digest(data: bytes, digest: Any) -> None:
    if not isinstance(digest, str) or not digest:
        return
    algorithm, separator, expected = digest.partition(":")
    if separator != ":" or algorithm != "sha256":
        return
    actual = hashlib.sha256(data).hexdigest()
    if not hmac.compare_digest(actual, expected.lower()):
        raise ModInstallError("The downloaded ZIP did not match GitHub's SHA-256 digest.")


def jar_from_release_zip(archive_data: bytes) -> tuple[str, bytes]:
    """Read the single runnable Minecraft Remote jar from a release ZIP."""

    try:
        with ZipFile(io.BytesIO(archive_data)) as archive:
            candidates = []
            for member in archive.infolist():
                filename = Path(member.filename).name
                if (
                    not member.is_dir()
                    and filename.startswith("minecraft-remote-")
                    and filename.endswith(".jar")
                    and not filename.endswith("-sources.jar")
                    and "-dev" not in filename
                ):
                    candidates.append(member)
            if len(candidates) != 1:
                raise ModInstallError(
                    f"Expected one runnable mod jar in the release ZIP, found {len(candidates)}."
                )
            member = candidates[0]
            if member.file_size > MAX_DOWNLOAD_BYTES:
                raise ModInstallError("The mod jar inside the release ZIP is unexpectedly large.")
            return Path(member.filename).name, archive.read(member)
    except BadZipFile as error:
        raise ModInstallError("The downloaded release asset was not a valid ZIP file.") from error


def install_jar(jar_name: str, jar_data: bytes, minecraft_dir: Path) -> tuple[Path, tuple[Path, ...]]:
    """Atomically install a jar and remove older Minecraft Remote jars."""

    mods_dir = minecraft_dir.expanduser() / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)
    target = mods_dir / jar_name
    temporary = mods_dir / f".{jar_name}.tmp"
    try:
        temporary.write_bytes(jar_data)
        temporary.replace(target)
    except OSError as error:
        temporary.unlink(missing_ok=True)
        raise ModInstallError(f"Could not write the mod to {mods_dir}: {error}") from error

    removed = []
    for old_jar in sorted(mods_dir.glob("minecraft-remote*.jar")):
        if old_jar != target:
            try:
                old_jar.unlink()
            except OSError as error:
                raise ModInstallError(f"Installed {target}, but could not remove {old_jar}: {error}") from error
            removed.append(old_jar)
    return target, tuple(removed)


def install_mod(
    package_version: str,
    *,
    minecraft_dir: Path | None = None,
    latest: bool = False,
    release_tag: str | None = None,
) -> InstallResult:
    """Download and install the matching prebuilt mod release."""

    release = resolve_release(package_version, latest=latest, release_tag=release_tag)
    asset = select_release_asset(release)
    asset_name = str(asset["name"])
    archive_data = _read_url(str(asset["browser_download_url"]))
    _verify_digest(archive_data, asset.get("digest"))
    jar_name, jar_data = jar_from_release_zip(archive_data)
    target, removed = install_jar(jar_name, jar_data, minecraft_dir or default_minecraft_dir())
    return InstallResult(
        release_tag=str(release.get("tag_name", release_tag or "unknown")),
        asset_name=asset_name,
        jar_path=target,
        removed_jars=removed,
    )
