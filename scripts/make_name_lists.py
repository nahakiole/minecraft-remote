"""Generate the block, item and mob name lists for the docs.

The names come from the game itself: the Minecraft jar that the mod build
downloads holds every block and mob ID with its English name. Build the mod
once (``./gradlew build``) so the jar is there, then run::

    uv run python scripts/make_name_lists.py

Run it again after moving to a new Minecraft version.
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "assets" / "names" / "names.json"

#: Things with a body that are not mobs.
NOT_MOBS = {"armor_stand", "mannequin", "player"}
#: Monsters that never spawn by themselves in a biome, so the game data does not mark them.
MORE_MONSTERS = {
    "breeze", "camel_husk", "creaking", "elder_guardian", "ender_dragon", "endermite", "evoker", "giant",
    "illusioner", "phantom", "piglin_brute", "ravager", "shulker", "silverfish", "vex", "vindicator", "warden",
    "wither", "zoglin", "zombie_nautilus",
}
#: The jungle lists ocelots with its monsters. They are animals.
NOT_MONSTERS = {"ocelot"}
WATER_KINDS = {"water_creature", "water_ambient", "underground_water_creature", "axolotls"}
MORE_WATER = {"tadpole", "turtle"}


def minecraft_version() -> str:
    text = (ROOT / "gradle.properties").read_text(encoding="utf-8")
    return re.search(r"^minecraft_version=(.+)$", text, re.MULTILINE).group(1).strip()


def find_jar(version: str) -> Path:
    cache = Path.home() / ".gradle" / "caches" / "fabric-loom" / "minecraftMaven" / "net" / "minecraft" / "minecraft-merged"
    jars = sorted(cache.glob(f"{version}-*/minecraft-merged-{version}-*.jar"))
    if not jars:
        raise SystemExit(f"No Minecraft {version} jar found in {cache}. Run ./gradlew build first.")
    return jars[-1]


def spawn_kinds(jar: zipfile.ZipFile) -> dict[str, set[str]]:
    """mob -> the spawn groups the world generation lists it in (monster, creature, ...)."""

    kinds: dict[str, set[str]] = {}

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            groups = dict(node.get("spawners")) if isinstance(node.get("spawners"), dict) else {}
            for kind, override in (node.get("spawn_overrides") or {}).items():
                groups[kind] = groups.get(kind, []) + override.get("spawns", [])
            for kind, spawns in groups.items():
                for spawn in spawns if isinstance(spawns, list) else []:
                    if isinstance(spawn, dict) and "type" in spawn:
                        kinds.setdefault(spawn["type"].split(":")[1], set()).add(kind)
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for name in jar.namelist():
        if name.startswith("data/minecraft/worldgen/") and name.endswith(".json"):
            walk(json.loads(jar.read(name)))
    return kinds


def collect(jar_path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(jar_path) as jar:
        files = jar.namelist()
        words = json.loads(jar.read("assets/minecraft/lang/en_us.json"))
        real_blocks = {Path(name).stem for name in files if re.fullmatch(r"assets/minecraft/blockstates/\w+\.json", name)}
        real_items = {Path(name).stem for name in files if re.fullmatch(r"assets/minecraft/items/\w+\.json", name)}
        living = {Path(name).stem for name in files if re.fullmatch(r"data/minecraft/loot_table/entities/\w+\.json", name)}
        kinds = spawn_kinds(jar)

    blocks = sorted(
        ([key.split(".")[2], name] for key, name in words.items()
         if re.fullmatch(r"block\.minecraft\.\w+", key) and key.split(".")[2] in real_blocks),
        key=lambda pair: pair[1].lower(),
    )
    # An item is named as an item, or after the block it places.
    items = sorted(
        ([item, words.get(f"item.minecraft.{item}") or words[f"block.minecraft.{item}"]] for item in real_items
         if f"item.minecraft.{item}" in words or f"block.minecraft.{item}" in words),
        key=lambda pair: pair[1].lower(),
    )
    mobs = []
    for key, name in words.items():
        if not re.fullmatch(r"entity\.minecraft\.\w+", key):
            continue
        mob = key.split(".")[2]
        if mob not in living or mob in NOT_MOBS:
            continue
        found = kinds.get(mob, set())
        if mob in MORE_MONSTERS or ("monster" in found and mob not in NOT_MONSTERS):
            group = "monster"
        elif mob in MORE_WATER or found & WATER_KINDS:
            group = "water"
        else:
            group = "animal"
        mobs.append([mob, name, group])
    mobs.sort(key=lambda entry: entry[1].lower())
    if len(blocks) < 900 or len(items) < 1000 or len(mobs) < 70:
        raise SystemExit(
            f"Only {len(blocks)} blocks, {len(items)} items and {len(mobs)} mobs found: the jar layout may have changed."
        )
    return {"version": minecraft_version(), "blocks": blocks, "items": items, "mobs": mobs}


def main() -> None:
    data = collect(find_jar(minecraft_version()))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
    groups = {group: sum(1 for mob in data["mobs"] if mob[2] == group) for group in ("animal", "water", "monster")}
    print(
        f"Wrote {len(data['blocks'])} blocks, {len(data['items'])} items and {len(data['mobs'])} mobs {groups} "
        f"to {OUTPUT.relative_to(ROOT)}"
    )


if __name__ == "__main__":
    main()
