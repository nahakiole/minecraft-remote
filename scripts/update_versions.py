from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROPERTIES = ROOT / "gradle.properties"


def get_json(url: str):
    with urllib.request.urlopen(url, timeout=20) as response:
        return json.load(response)


def get_text(url: str) -> str:
    with urllib.request.urlopen(url, timeout=20) as response:
        return response.read().decode("utf-8")


def latest_loom() -> str:
    metadata = get_text("https://maven.fabricmc.net/net/fabricmc/fabric-loom/maven-metadata.xml")
    import xml.etree.ElementTree as ET

    root = ET.fromstring(metadata)
    release = root.findtext("./versioning/release")
    if not release:
        raise RuntimeError("No Fabric Loom release found")
    return release


def replace_property(text: str, key: str, value: str) -> str:
    return re.sub(rf"^{re.escape(key)}=.*$", f"{key}={value}", text, flags=re.MULTILINE)


def main() -> int:
    manifest = get_json("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json")
    mc_version = manifest["latest"]["release"]
    version_url = next(version["url"] for version in manifest["versions"] if version["id"] == mc_version)
    mc_metadata = get_json(version_url)
    java_version = str(mc_metadata["javaVersion"]["majorVersion"])

    loader_data = get_json(f"https://meta.fabricmc.net/v2/versions/loader/{mc_version}")
    stable_loaders = [entry["loader"]["version"] for entry in loader_data if entry["loader"]["stable"]]
    if not stable_loaders:
        raise RuntimeError(f"No stable Fabric Loader found for Minecraft {mc_version}")

    text = PROPERTIES.read_text()
    text = replace_property(text, "minecraft_version", mc_version)
    text = replace_property(text, "loader_version", stable_loaders[0])
    text = replace_property(text, "loom_version", latest_loom())
    text = replace_property(text, "java_version", java_version)
    PROPERTIES.write_text(text)

    print(f"Updated {PROPERTIES}")
    print(f"Minecraft {mc_version}, Java {java_version}, Fabric Loader {stable_loaders[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
