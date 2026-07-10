from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def project_versions() -> tuple[str, int]:
    properties = {}
    for line in (ROOT / "gradle.properties").read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            properties[key.strip()] = value.strip()
    try:
        return properties["minecraft_version"], int(properties["java_version"])
    except (KeyError, ValueError) as error:
        raise RuntimeError("minecraft_version and java_version must be set in gradle.properties.") from error


MINECRAFT_VERSION, REQUIRED_JAVA = project_versions()


def minecraft_dir() -> Path:
    system = platform.system()
    home = Path.home()
    if system == "Windows":
        appdata = os.environ.get("APPDATA")
        if not appdata:
            raise RuntimeError("APPDATA is not set; pass --minecraft-dir explicitly.")
        return Path(appdata) / ".minecraft"
    if system == "Darwin":
        return home / "Library" / "Application Support" / "minecraft"
    return home / ".minecraft"


def check_java() -> None:
    java = Path(os.environ["JAVA_HOME"]) / "bin" / ("java.exe" if platform.system() == "Windows" else "java") if os.environ.get("JAVA_HOME") else "java"
    try:
        completed = subprocess.run([str(java), "-version"], check=False, capture_output=True, text=True)
    except FileNotFoundError as error:
        raise RuntimeError(
            f"JDK {REQUIRED_JAVA} is required, but java was not found. Install it and set JAVA_HOME."
        ) from error

    output = completed.stderr + completed.stdout
    match = re.search(r'version "([^"]+)"', output)
    if not match:
        raise RuntimeError(f"Could not determine Java version. Install JDK {REQUIRED_JAVA} and set JAVA_HOME.")

    version = match.group(1)
    major = int(version.split(".")[1] if version.startswith("1.") else version.split(".")[0])
    if major < REQUIRED_JAVA:
        raise RuntimeError(
            f"JDK {REQUIRED_JAVA} is required for Minecraft {MINECRAFT_VERSION}. Current java version: {version}. "
            f"Set JAVA_HOME to a JDK {REQUIRED_JAVA} installation."
        )


def build_mod() -> None:
    check_java()
    if platform.system() == "Windows":
        wrapper = ROOT / "gradlew.bat"
        command = ["cmd", "/c", "gradlew.bat", "build"]
    else:
        wrapper = ROOT / "gradlew"
        command = ["./gradlew", "build"]

    if not wrapper.exists():
        raise RuntimeError("Gradle wrapper is missing. Expected wrapper pinned to Gradle 9.5.0.")

    try:
        subprocess.run(command, cwd=ROOT, check=True)
    except FileNotFoundError as error:
        raise RuntimeError(
            f"JDK {REQUIRED_JAVA} is required to build the mod. Install it and set JAVA_HOME."
        ) from error


def find_mod_jar() -> Path:
    candidates = [
        path for path in (ROOT / "build" / "libs").glob("minecraft-remote-*.jar")
        if not path.name.endswith("-sources.jar") and "dev" not in path.name
    ]
    if not candidates:
        raise RuntimeError("No built mod jar found in build/libs.")
    return sorted(candidates, key=lambda path: path.stat().st_mtime)[-1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and install the Minecraft Remote Fabric mod.")
    parser.add_argument("--minecraft-dir", type=Path, default=minecraft_dir(), help="Path to the .minecraft directory.")
    parser.add_argument("--skip-build", action="store_true", help="Copy the newest existing jar without running Gradle.")
    args = parser.parse_args()

    if not args.skip_build:
        build_mod()

    jar = find_mod_jar()
    mods_dir = args.minecraft_dir / "mods"
    mods_dir.mkdir(parents=True, exist_ok=True)
    target = mods_dir / jar.name
    shutil.copy2(jar, target)
    print(f"Installed {jar.name} to {target}")
    print(f"Make sure your launcher profile uses Fabric Loader for Minecraft {MINECRAFT_VERSION}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
