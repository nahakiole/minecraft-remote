"""Crafting recipes and the clicks that craft them.

Most programs use :meth:`MinecraftRemote.craft` and :meth:`MinecraftRemote.recipes`.
This module holds the recipe table and the step-by-step crafting procedure.
Every function takes the client as its first argument and uses only commands
that older mods already understand (``state``, ``inventory``, ``container``,
``click_slot``, ``scan_blocks``, ``interact_block``, ``key`` and ``chat``).

How a craft works:

1. Check the inventory for the ingredients, before any click.
2. Pick the grid: the 2x2 grid of your own inventory for small recipes, or a
   crafting table for 3x3 recipes. With no screen open, Minecraft's active
   menu is the player's inventory menu, so its 2x2 grid can be clicked without
   opening the inventory screen. A crafting table that is not open yet is
   opened with ``interact_block`` and closed again at the end.
3. Pick up an ingredient stack, right-click one item into each grid cell, and
   put the rest of the stack back where it came from.
4. Wait for the result slot, shift-click it into the inventory, and check that
   the inventory count of the result went up.

Nothing is left in the grid or on the mouse cursor when a craft fails.
"""

from __future__ import annotations

import difflib
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Mapping

from .client import MinecraftRemoteError, MinecraftRemotePauseError, MinecraftRemoteTargetError
from .models import full_id, name_matcher, short_name

if TYPE_CHECKING:  # pragma: no cover
    from .client import MinecraftRemote


INVENTORY_SCREEN = "InventoryScreen"
TABLE_SCREEN = "CraftingScreen"
TABLE_SEARCH_RADIUS = 4
RESULT_TIMEOUT = 2.0
OPEN_TIMEOUT = 3.0
CLOSE_TIMEOUT = 1.5
POLL_SECONDS = 0.05

# Logical inventory() slots 36-39 are armor. They are never used as ingredients.
ARMOR_SLOTS = frozenset(range(36, 40))


@dataclass(frozen=True)
class Ingredient:
    """Items that can fill one recipe key. ``label`` is used in messages."""

    label: str
    items: tuple[str, ...]


@dataclass(frozen=True)
class Recipe:
    """A recipe placed in the top-left corner of the grid.

    ``rows`` uses one character per cell and a space for an empty cell.
    ``output`` is the result item, or ``None`` when ``output_from`` picks it
    from the ingredient chosen for ``output_key`` (any log makes its own planks).

    ``name`` is unique in :data:`RECIPES`. ``item`` is the name a program
    passes to ``craft``; it differs from ``name`` only when one item has
    several recipes, such as ``iron_ingot_from_nuggets`` and
    ``iron_ingot_from_iron_block``, which are both ``item="iron_ingot"``.

    ``shapeless`` recipes accept their ingredients anywhere in the grid.
    The crafting code still places them in ``rows``; the flag only
    documents that the order does not matter.
    """

    name: str
    rows: tuple[str, ...]
    keys: Mapping[str, Ingredient]
    output: str | None = None
    makes: int = 1
    output_key: str | None = None
    output_from: Mapping[str, str] = field(default_factory=dict)
    item: str = ""
    shapeless: bool = False

    @property
    def title(self) -> str:
        """The name used in messages: the item for variants, else ``name``."""

        return self.item or self.name

    @property
    def width(self) -> int:
        return max(len(row) for row in self.rows)

    @property
    def height(self) -> int:
        return len(self.rows)

    @property
    def fits_inventory_grid(self) -> bool:
        return self.width <= 2 and self.height <= 2

    def needs(self) -> dict[str, int]:
        """How many items of each key one craft uses."""

        counts: dict[str, int] = {}
        for row in self.rows:
            for char in row:
                if char != " ":
                    counts[char] = counts.get(char, 0) + 1
        return counts

    def output_for(self, choice: Mapping[str, str]) -> str:
        if self.output is not None:
            return self.output
        assert self.output_key is not None
        return self.output_from[choice[self.output_key]]


# ---------------------------------------------------------------------------
# Recipe table
# ---------------------------------------------------------------------------

def _mc(name: str) -> str:
    return f"minecraft:{name}"


def _one(name: str) -> Ingredient:
    return Ingredient(name, (_mc(name),))


def _any(label: str, names) -> Ingredient:
    return Ingredient(label, tuple(_mc(name) for name in names))


# Wood types and the blocks that turn into their planks.
_TREE_WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak")
_NETHER_WOODS = ("crimson", "warped")
WOOD_TYPES = _TREE_WOODS + _NETHER_WOODS + ("bamboo",)

WOOD_LOGS: dict[str, tuple[str, ...]] = {}
for _wood in _TREE_WOODS:
    WOOD_LOGS[_wood] = tuple(
        _mc(name) for name in (f"{_wood}_log", f"{_wood}_wood", f"stripped_{_wood}_log", f"stripped_{_wood}_wood")
    )
for _wood in _NETHER_WOODS:
    WOOD_LOGS[_wood] = tuple(
        _mc(name) for name in (f"{_wood}_stem", f"{_wood}_hyphae", f"stripped_{_wood}_stem", f"stripped_{_wood}_hyphae")
    )
WOOD_LOGS["bamboo"] = (_mc("bamboo_block"), _mc("stripped_bamboo_block"))

LOG_TO_PLANKS = {log: _mc(f"{wood}_planks") for wood, logs in WOOD_LOGS.items() for log in logs}
PLANKS = tuple(_mc(f"{wood}_planks") for wood in WOOD_TYPES)
ANY_PLANKS = Ingredient("planks", PLANKS)
ANY_LOG = Ingredient("logs", tuple(LOG_TO_PLANKS))
# Minecraft's #logs tag (smoker, campfire): every log, wood and stem, but no bamboo blocks.
BURNABLE_LOGS = Ingredient("logs", tuple(log for wood in WOOD_TYPES if wood != "bamboo" for log in WOOD_LOGS[wood]))
ANY_WOODEN_SLAB = Ingredient("wooden slabs", tuple(_mc(f"{wood}_slab") for wood in WOOD_TYPES))
STICK = _one("stick")
STONE_MATERIALS = _any("cobblestone", ("cobblestone", "cobbled_deepslate", "blackstone"))
COAL = _any("coal or charcoal", ("coal", "charcoal"))
SAND = _any("sand", ("sand", "red_sand"))
SOUL_BASE = _any("soul sand or soul soil", ("soul_sand", "soul_soil"))
MUSHROOM = _any("mushrooms", ("brown_mushroom", "red_mushroom"))
COLORS = (
    "white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray",
    "light_gray", "cyan", "purple", "blue", "brown", "green", "red", "black",
)
ANY_WOOL = _any("wool", (f"{color}_wool" for color in COLORS))

RECIPES: dict[str, Recipe] = {}


def _add(
    name: str,
    rows: tuple[str, ...],
    keys: Mapping[str, Ingredient],
    makes: int = 1,
    item: str = "",
    **extra: Any,
) -> None:
    if name in RECIPES:
        raise ValueError(f"recipe {name} is listed twice")
    output = None if "output_from" in extra else _mc(item or name)
    RECIPES[name] = Recipe(name, rows, dict(keys), output=output, makes=makes, item=item, **extra)


def _shapeless(name: str, parts: tuple[tuple[Ingredient, int], ...], makes: int = 1, item: str = "") -> None:
    """Add a shapeless recipe. Up to 4 items fit the inventory's 2x2 grid."""

    cells = "".join(chr(ord("A") + number) * count for number, (_, count) in enumerate(parts))
    width = 2 if len(cells) <= 4 else 3
    rows = tuple(cells[start:start + width] for start in range(0, len(cells), width))
    keys = {chr(ord("A") + number): ingredient for number, (ingredient, _) in enumerate(parts)}
    _add(name, rows, keys, makes=makes, item=item, shapeless=True)


# Planks: one log (or wood, stem, or stripped log) makes four planks.
for _wood, _logs in WOOD_LOGS.items():
    _add(
        f"{_wood}_planks",
        ("L",),
        {"L": Ingredient(f"{_wood}_log" if _wood in _TREE_WOODS else short_name(_logs[0]), _logs)},
        makes=2 if _wood == "bamboo" else 4,
    )
_add("planks", ("L",), {"L": ANY_LOG}, makes=4, output_key="L", output_from=LOG_TO_PLANKS)

# Basics.
_add("stick", ("P", "P"), {"P": ANY_PLANKS}, makes=4)
_add("crafting_table", ("PP", "PP"), {"P": ANY_PLANKS})
_add("chest", ("PPP", "P P", "PPP"), {"P": ANY_PLANKS})
_add("furnace", ("CCC", "C C", "CCC"), {"C": STONE_MATERIALS})
_add("torch", ("C", "S"), {"C": COAL, "S": STICK}, makes=4)
_add("soul_torch", ("C", "S", "B"), {"C": COAL, "S": STICK, "B": SOUL_BASE}, makes=4)
_add("ladder", ("S S", "SSS", "S S"), {"S": STICK}, makes=3)
_add("bread", ("WWW",), {"W": _one("wheat")})
_add("bowl", ("P P", " P "), {"P": ANY_PLANKS}, makes=4)
_add("bucket", ("I I", " I "), {"I": _one("iron_ingot")})
_add("paper", ("SSS",), {"S": _one("sugar_cane")}, makes=3)
_shapeless("book", ((_one("paper"), 3), (_one("leather"), 1)))
_shapeless("writable_book", ((_one("book"), 1), (_one("ink_sac"), 1), (_one("feather"), 1)))
_add("white_wool", ("SS", "SS"), {"S": _one("string")})
_add("leather", ("HH", "HH"), {"H": _one("rabbit_hide")})

# Tools: the head material and two sticks (one for a sword).
_TOOL_MATERIALS = {
    "wooden": ANY_PLANKS,
    "stone": STONE_MATERIALS,
    "copper": _one("copper_ingot"),
    "iron": _one("iron_ingot"),
    "golden": _one("gold_ingot"),
    "diamond": _one("diamond"),
}
_TOOL_SHAPES = {
    "pickaxe": ("MMM", " S ", " S "),
    "axe": ("MM", "MS", " S"),
    "shovel": ("M", "S", "S"),
    "sword": ("M", "M", "S"),
    "hoe": ("MM", " S", " S"),
}
for _material, _ingredient in _TOOL_MATERIALS.items():
    for _tool, _shape in _TOOL_SHAPES.items():
        _add(f"{_material}_{_tool}", _shape, {"M": _ingredient, "S": STICK})

# Armor: helmet, chestplate, leggings and boots from one material.
_ARMOR_MATERIALS = {
    "leather": _one("leather"),
    "copper": _one("copper_ingot"),
    "iron": _one("iron_ingot"),
    "golden": _one("gold_ingot"),
    "diamond": _one("diamond"),
}
_ARMOR_SHAPES = {
    "helmet": ("MMM", "M M"),
    "chestplate": ("M M", "MMM", "MMM"),
    "leggings": ("MMM", "M M", "M M"),
    "boots": ("M M", "M M"),
}
for _material, _ingredient in _ARMOR_MATERIALS.items():
    for _piece, _shape in _ARMOR_SHAPES.items():
        _add(f"{_material}_{_piece}", _shape, {"M": _ingredient})
_add("turtle_helmet", ("SSS", "S S"), {"S": _one("turtle_scute")})
_add("wolf_armor", ("S  ", "SSS", "S S"), {"S": _one("armadillo_scute")})
_add("leather_horse_armor", ("L L", "LLL", "L L"), {"L": _one("leather")})
_add("shield", ("PIP", "PPP", " P "), {"P": ANY_PLANKS, "I": _one("iron_ingot")})

# Other tools and weapons.
_add("bow", (" SR", "S R", " SR"), {"S": STICK, "R": _one("string")})
_add("tripwire_hook", ("I", "S", "P"), {"I": _one("iron_ingot"), "S": STICK, "P": ANY_PLANKS}, makes=2)
_add(
    "crossbow",
    ("SIS", "RTR", " S "),
    {"S": STICK, "I": _one("iron_ingot"), "R": _one("string"), "T": _one("tripwire_hook")},
)
_add("arrow", ("F", "S", "E"), {"F": _one("flint"), "S": STICK, "E": _one("feather")}, makes=4)
_add("fishing_rod", ("  S", " SR", "S R"), {"S": STICK, "R": _one("string")})
_add("carrot_on_a_stick", ("F ", " C"), {"F": _one("fishing_rod"), "C": _one("carrot")})
_add("warped_fungus_on_a_stick", ("F ", " W"), {"F": _one("fishing_rod"), "W": _one("warped_fungus")})
_shapeless("flint_and_steel", ((_one("iron_ingot"), 1), (_one("flint"), 1)))
_add("shears", (" I", "I "), {"I": _one("iron_ingot")})
_add("compass", (" I ", "IRI", " I "), {"I": _one("iron_ingot"), "R": _one("redstone")})
_add("recovery_compass", ("EEE", "ECE", "EEE"), {"E": _one("echo_shard"), "C": _one("compass")})
_add("clock", (" G ", "GRG", " G "), {"G": _one("gold_ingot"), "R": _one("redstone")})
_add("spyglass", ("A", "C", "C"), {"A": _one("amethyst_shard"), "C": _one("copper_ingot")})
_add("brush", ("F", "C", "S"), {"F": _one("feather"), "C": _one("copper_ingot"), "S": STICK})
_add("map", ("PPP", "PCP", "PPP"), {"P": _one("paper"), "C": _one("compass")})
_add("bundle", ("S", "L"), {"S": _one("string"), "L": _one("leather")})

# Wooden blocks: each needs planks of its own wood type.
for _wood in WOOD_TYPES:
    _planks = _one(f"{_wood}_planks")
    _add(f"{_wood}_door", ("PP", "PP", "PP"), {"P": _planks}, makes=3)
    _add(f"{_wood}_trapdoor", ("PPP", "PPP"), {"P": _planks}, makes=2)
    _add(f"{_wood}_fence", ("PSP", "PSP"), {"P": _planks, "S": STICK}, makes=3)
    _add(f"{_wood}_fence_gate", ("SPS", "SPS"), {"P": _planks, "S": STICK})
    _add(f"{_wood}_slab", ("PPP",), {"P": _planks}, makes=6)
    _add(f"{_wood}_stairs", ("P  ", "PP ", "PPP"), {"P": _planks}, makes=4)
    _add(f"{_wood}_sign", ("PPP", "PPP", " S "), {"P": _planks, "S": STICK}, makes=3)
    _add(f"{_wood}_pressure_plate", ("PP",), {"P": _planks})
    _add(f"{_wood}_button", ("P",), {"P": _planks})
# Boats: tree woods only. Bamboo makes a raft; nether wood makes no boat.
for _wood in _TREE_WOODS:
    _add(f"{_wood}_boat", ("P P", "PPP"), {"P": _one(f"{_wood}_planks")})
    _shapeless(f"{_wood}_chest_boat", ((_one("chest"), 1), (_one(f"{_wood}_boat"), 1)))
_add("bamboo_raft", ("P P", "PPP"), {"P": _one("bamboo_planks")})
_shapeless("bamboo_chest_raft", ((_one("chest"), 1), (_one("bamboo_raft"), 1)))

# Stone building blocks.
for _stone in ("cobblestone", "stone"):
    _add(f"{_stone}_slab", ("SSS",), {"S": _one(_stone)}, makes=6)
    _add(f"{_stone}_stairs", ("S  ", "SS ", "SSS"), {"S": _one(_stone)}, makes=4)
_add("cobblestone_wall", ("CCC", "CCC"), {"C": _one("cobblestone")}, makes=6)
_add("stone_bricks", ("SS", "SS"), {"S": _one("stone")}, makes=4)
_add("stone_brick_slab", ("SSS",), {"S": _one("stone_bricks")}, makes=6)
_add("stone_brick_stairs", ("S  ", "SS ", "SSS"), {"S": _one("stone_bricks")}, makes=4)
_add("chiseled_stone_bricks", ("S", "S"), {"S": _one("stone_brick_slab")})
_add("smooth_stone_slab", ("SSS",), {"S": _one("smooth_stone")}, makes=6)
_add("stone_pressure_plate", ("SS",), {"S": _one("stone")})
_add("stone_button", ("S",), {"S": _one("stone")})
_add("bricks", ("BB", "BB"), {"B": _one("brick")})
_add("flower_pot", ("B B", " B "), {"B": _one("brick")})
_add("decorated_pot", (" B ", "B B", " B "), {"B": _one("brick")})
_add("glass_pane", ("GGG", "GGG"), {"G": _one("glass")}, makes=16)
_add("glass_bottle", ("G G", " G "), {"G": _one("glass")}, makes=3)
_add("snow_block", ("SS", "SS"), {"S": _one("snowball")})
_add("glowstone", ("GG", "GG"), {"G": _one("glowstone_dust")})
_add("quartz_block", ("QQ", "QQ"), {"Q": _one("quartz")})
_add("honeycomb_block", ("HH", "HH"), {"H": _one("honeycomb")})
_add("honey_block", ("HH", "HH"), {"H": _one("honey_bottle")})
_add("tnt", ("GSG", "SGS", "GSG"), {"G": _one("gunpowder"), "S": SAND})
_add("jack_o_lantern", ("P", "T"), {"P": _one("carved_pumpkin"), "T": _one("torch")})
_add("lantern", ("NNN", "NTN", "NNN"), {"N": _one("iron_nugget"), "T": _one("torch")})
_add("soul_lantern", ("NNN", "NTN", "NNN"), {"N": _one("iron_nugget"), "T": _one("soul_torch")})
_add("scaffolding", ("BSB", "B B", "B B"), {"B": _one("bamboo"), "S": _one("string")}, makes=6)
_add("candle", ("S", "H"), {"S": _one("string"), "H": _one("honeycomb")})
_add("beehive", ("PPP", "HHH", "PPP"), {"P": ANY_PLANKS, "H": _one("honeycomb")})

# Wool colours: beds and carpets.
for _color in COLORS:
    _add(f"{_color}_bed", ("WWW", "PPP"), {"W": _one(f"{_color}_wool"), "P": ANY_PLANKS})
    _add(f"{_color}_carpet", ("WW",), {"W": _one(f"{_color}_wool")}, makes=3)
# "bed": three wool of one colour make a bed of that colour.
_add(
    "bed", ("WWW", "PPP"), {"W": ANY_WOOL, "P": ANY_PLANKS},
    output_key="W", output_from={_mc(f"{color}_wool"): _mc(f"{color}_bed") for color in COLORS},
)

# Work stations and storage.
_add("barrel", ("PSP", "P P", "PSP"), {"P": ANY_PLANKS, "S": ANY_WOODEN_SLAB})
_add("blast_furnace", ("III", "IFI", "SSS"), {"I": _one("iron_ingot"), "F": _one("furnace"), "S": _one("smooth_stone")})
_add("smoker", (" L ", "LFL", " L "), {"L": BURNABLE_LOGS, "F": _one("furnace")})
_add("campfire", (" S ", "SCS", "LLL"), {"S": STICK, "C": COAL, "L": BURNABLE_LOGS})
_add("soul_campfire", (" S ", "SBS", "LLL"), {"S": STICK, "B": SOUL_BASE, "L": BURNABLE_LOGS})
_add("enchanting_table", (" B ", "DOD", "OOO"), {"B": _one("book"), "D": _one("diamond"), "O": _one("obsidian")})
_add("bookshelf", ("PPP", "BBB", "PPP"), {"P": ANY_PLANKS, "B": _one("book")})
_add("anvil", ("BBB", " I ", "III"), {"B": _one("iron_block"), "I": _one("iron_ingot")})
_add("smithing_table", ("II", "PP", "PP"), {"I": _one("iron_ingot"), "P": ANY_PLANKS})
_add("grindstone", ("SLS", "P P"), {"S": STICK, "L": _one("stone_slab"), "P": ANY_PLANKS})
_add("stonecutter", (" I ", "SSS"), {"I": _one("iron_ingot"), "S": _one("stone")})
_add("loom", ("SS", "PP"), {"S": _one("string"), "P": ANY_PLANKS})
_add("cartography_table", ("AA", "PP", "PP"), {"A": _one("paper"), "P": ANY_PLANKS})
_add("fletching_table", ("FF", "PP", "PP"), {"F": _one("flint"), "P": ANY_PLANKS})
_add("lectern", ("SSS", " B ", " S "), {"S": ANY_WOODEN_SLAB, "B": _one("bookshelf")})
_add("composter", ("S S", "S S", "SSS"), {"S": ANY_WOODEN_SLAB})
_add("brewing_stand", (" B ", "CCC"), {"B": _one("blaze_rod"), "C": STONE_MATERIALS})
_add("cauldron", ("I I", "I I", "III"), {"I": _one("iron_ingot")})
_add("beacon", ("GGG", "GNG", "OOO"), {"G": _one("glass"), "N": _one("nether_star"), "O": _one("obsidian")})
_add("respawn_anchor", ("OOO", "GGG", "OOO"), {"O": _one("crying_obsidian"), "G": _one("glowstone")})
_add("lodestone", ("SSS", "SIS", "SSS"), {"S": _one("chiseled_stone_bricks"), "I": _one("iron_ingot")})
_add("jukebox", ("PPP", "PDP", "PPP"), {"P": ANY_PLANKS, "D": _one("diamond")})
_add("note_block", ("PPP", "PRP", "PPP"), {"P": ANY_PLANKS, "R": _one("redstone")})
_add("ender_chest", ("OOO", "OEO", "OOO"), {"O": _one("obsidian"), "E": _one("ender_eye")})
_add("end_crystal", ("GGG", "GEG", "GTG"), {"G": _one("glass"), "E": _one("ender_eye"), "T": _one("ghast_tear")})
_add("conduit", ("NNN", "NHN", "NNN"), {"N": _one("nautilus_shell"), "H": _one("heart_of_the_sea")})
_add("shulker_box", ("S", "C", "S"), {"S": _one("shulker_shell"), "C": _one("chest")})
_shapeless("trapped_chest", ((_one("chest"), 1), (_one("tripwire_hook"), 1)))
_add("item_frame", ("SSS", "SLS", "SSS"), {"S": STICK, "L": _one("leather")})
_add("painting", ("SSS", "SWS", "SSS"), {"S": STICK, "W": ANY_WOOL})
_add("armor_stand", ("SSS", " S ", "SPS"), {"S": STICK, "P": _one("smooth_stone_slab")})
_add("iron_bars", ("III", "III"), {"I": _one("iron_ingot")}, makes=16)
_add("lightning_rod", ("C", "C", "C"), {"C": _one("copper_ingot")})

# Rails and minecarts.
_add("rail", ("I I", "ISI", "I I"), {"I": _one("iron_ingot"), "S": STICK}, makes=16)
_add(
    "powered_rail", ("G G", "GSG", "GRG"),
    {"G": _one("gold_ingot"), "S": STICK, "R": _one("redstone")}, makes=6,
)
_add(
    "detector_rail", ("I I", "IPI", "IRI"),
    {"I": _one("iron_ingot"), "P": _one("stone_pressure_plate"), "R": _one("redstone")}, makes=6,
)
_add(
    "activator_rail", ("ISI", "ITI", "ISI"),
    {"I": _one("iron_ingot"), "S": STICK, "T": _one("redstone_torch")}, makes=6,
)
_add("minecart", ("I I", "III"), {"I": _one("iron_ingot")})
for _cargo in ("chest", "furnace", "hopper", "tnt"):
    _shapeless(f"{_cargo}_minecart", ((_one(_cargo), 1), (_one("minecart"), 1)))

# Redstone.
_add("redstone_torch", ("R", "S"), {"R": _one("redstone"), "S": STICK})
_add("lever", ("S", "C"), {"S": STICK, "C": _one("cobblestone")})
_add(
    "piston", ("PPP", "CIC", "CRC"),
    {"P": ANY_PLANKS, "C": _one("cobblestone"), "I": _one("iron_ingot"), "R": _one("redstone")},
)
_add("sticky_piston", ("S", "P"), {"S": _one("slime_ball"), "P": _one("piston")})
_add("dispenser", ("CCC", "CBC", "CRC"), {"C": _one("cobblestone"), "B": _one("bow"), "R": _one("redstone")})
_add("dropper", ("CCC", "C C", "CRC"), {"C": _one("cobblestone"), "R": _one("redstone")})
_add("hopper", ("I I", "ICI", " I "), {"I": _one("iron_ingot"), "C": _one("chest")})
_add("observer", ("CCC", "RRQ", "CCC"), {"C": _one("cobblestone"), "R": _one("redstone"), "Q": _one("quartz")})
_add("repeater", ("TRT", "SSS"), {"T": _one("redstone_torch"), "R": _one("redstone"), "S": _one("stone")})
_add("comparator", (" T ", "TQT", "SSS"), {"T": _one("redstone_torch"), "Q": _one("quartz"), "S": _one("stone")})
_add("target", (" R ", "RHR", " R "), {"R": _one("redstone"), "H": _one("hay_block")})
_add(
    "daylight_detector", ("GGG", "QQQ", "SSS"),
    {"G": _one("glass"), "Q": _one("quartz"), "S": ANY_WOODEN_SLAB},
)
_add(
    "crafter", ("III", "ITI", "RDR"),
    {"I": _one("iron_ingot"), "T": _one("crafting_table"), "R": _one("redstone"), "D": _one("dropper")},
)

# Food.
_add(
    "cake", ("MMM", "SES", "WWW"),
    {"M": _one("milk_bucket"), "S": _one("sugar"), "E": _one("egg"), "W": _one("wheat")},
)
_add("cookie", ("WCW",), {"W": _one("wheat"), "C": _one("cocoa_beans")}, makes=8)
_shapeless("pumpkin_pie", ((_one("pumpkin"), 1), (_one("sugar"), 1), (_one("egg"), 1)))
_add("golden_apple", ("GGG", "GAG", "GGG"), {"G": _one("gold_ingot"), "A": _one("apple")})
_add("golden_carrot", ("NNN", "NCN", "NNN"), {"N": _one("gold_nugget"), "C": _one("carrot")})
_add("glistering_melon_slice", ("NNN", "NMN", "NNN"), {"N": _one("gold_nugget"), "M": _one("melon_slice")})
_add("melon", ("MMM", "MMM", "MMM"), {"M": _one("melon_slice")})
_shapeless("melon_seeds", ((_one("melon_slice"), 1),))
_shapeless("pumpkin_seeds", ((_one("pumpkin"), 1),), makes=4)
_shapeless("mushroom_stew", ((_one("bowl"), 1), (_one("brown_mushroom"), 1), (_one("red_mushroom"), 1)))
_shapeless("beetroot_soup", ((_one("bowl"), 1), (_one("beetroot"), 6)))
_shapeless(
    "rabbit_stew",
    ((_one("baked_potato"), 1), (_one("cooked_rabbit"), 1), (_one("bowl"), 1), (_one("carrot"), 1), (MUSHROOM, 1)),
)
_shapeless("sugar_from_sugar_cane", ((_one("sugar_cane"), 1),), item="sugar")
_shapeless("sugar_from_honey_bottle", ((_one("honey_bottle"), 1),), makes=3, item="sugar")

# Brewing and the End.
_shapeless("blaze_powder", ((_one("blaze_rod"), 1),), makes=2)
_shapeless("magma_cream", ((_one("blaze_powder"), 1), (_one("slime_ball"), 1)))
_shapeless("fermented_spider_eye", ((_one("spider_eye"), 1), (_one("brown_mushroom"), 1), (_one("sugar"), 1)))
_shapeless("ender_eye", ((_one("ender_pearl"), 1), (_one("blaze_powder"), 1)))
_shapeless("fire_charge", ((_one("gunpowder"), 1), (_one("blaze_powder"), 1), (COAL, 1)), makes=3)
_shapeless("firework_rocket", ((_one("paper"), 1), (_one("gunpowder"), 1)), makes=3)

# Bone meal, nuggets, and storage blocks and back.
_shapeless("bone_meal", ((_one("bone"), 1),), makes=3)
_shapeless("iron_nugget", ((_one("iron_ingot"), 1),), makes=9)
_shapeless("gold_nugget", ((_one("gold_ingot"), 1),), makes=9)
_add("iron_ingot_from_nuggets", ("NNN", "NNN", "NNN"), {"N": _one("iron_nugget")}, item="iron_ingot")
_add("gold_ingot_from_nuggets", ("NNN", "NNN", "NNN"), {"N": _one("gold_nugget")}, item="gold_ingot")
_shapeless("netherite_ingot", ((_one("netherite_scrap"), 4), (_one("gold_ingot"), 4)))
STORAGE_BLOCKS = {
    "iron_block": "iron_ingot",
    "gold_block": "gold_ingot",
    "diamond_block": "diamond",
    "emerald_block": "emerald",
    "lapis_block": "lapis_lazuli",
    "redstone_block": "redstone",
    "coal_block": "coal",
    "copper_block": "copper_ingot",
    "netherite_block": "netherite_ingot",
    "raw_iron_block": "raw_iron",
    "raw_gold_block": "raw_gold",
    "raw_copper_block": "raw_copper",
    "slime_block": "slime_ball",
    "hay_block": "wheat",
    "bone_block": "bone_meal",
    "dried_kelp_block": "dried_kelp",
}
for _block, _material in STORAGE_BLOCKS.items():
    _add(_block, ("MMM", "MMM", "MMM"), {"M": _one(_material)})
    _shapeless(f"{_material}_from_{_block}", ((_one(_block), 1),), makes=9, item=_material)


def _index() -> dict[str, tuple[Recipe, ...]]:
    """Map every name ``craft`` accepts to its recipes, the preferred one first."""

    index: dict[str, list[Recipe]] = {}
    for recipe in RECIPES.values():
        index.setdefault(recipe.name, []).append(recipe)
        if recipe.title != recipe.name:
            index.setdefault(recipe.title, []).append(recipe)
    return {name: tuple(recipes) for name, recipes in index.items()}


RECIPE_INDEX = _index()


def recipe_names(pattern: str | None = None) -> list[str]:
    """Return the sorted short names of everything :func:`craft` can make.

    Items with several recipes are listed once, by item name (``"iron_ingot"``,
    not ``"iron_ingot_from_nuggets"``). ``pattern`` keeps only matching names;
    ``*`` is a wildcard, so ``"iron_*"`` lists every iron item.
    """

    names = {recipe.title for recipe in RECIPES.values()}
    if pattern is not None:
        matches = name_matcher(pattern)
        names = {name for name in names if matches(_mc(name))}
    return sorted(names)


# Everyday names for items whose Minecraft ID is different.
ALIASES = {"eye_of_ender": "ender_eye", "eyes_of_ender": "ender_eye"}


def _lookup_name(item: str) -> tuple[str, str]:
    shown = str(item).strip()
    try:
        name = short_name(full_id(item))
    except (TypeError, ValueError):
        name = ""
    return shown, name


def find_recipes(item: str) -> tuple[Recipe, ...]:
    """Look up every recipe for ``item``, the preferred one first.

    ``"minecraft:"`` and plural ``s`` are optional.

    Raises:
        MinecraftRemoteTargetError: If there is no such recipe. The message
            suggests close names.
    """

    shown, name = _lookup_name(item)
    name = ALIASES.get(name, name)
    for candidate in (name, name[:-1] if name.endswith("s") else "", name[:-2] if name.endswith("es") else ""):
        if candidate in RECIPE_INDEX:
            return RECIPE_INDEX[candidate]
    message = f'I do not know a recipe for "{shown}".'
    suggestions = difflib.get_close_matches(name, recipe_names(), n=3, cutoff=0.6) if name else []
    if suggestions:
        message += " Did you mean " + " or ".join(f'"{suggestion}"' for suggestion in suggestions) + "?"
    message += " Try mc.recipes() to see what I can craft."
    raise MinecraftRemoteTargetError(message)


def find_recipe(item: str) -> Recipe:
    """Look up the preferred recipe for ``item``. See :func:`find_recipes`."""

    return find_recipes(item)[0]


# ---------------------------------------------------------------------------
# Ingredient checks
# ---------------------------------------------------------------------------

def _inventory_counts(inventory: Mapping[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for slot in inventory.get("slots", []):
        if slot.get("empty") or int(slot.get("slot", -1)) in ARMOR_SLOTS:
            continue
        item = slot.get("item")
        if isinstance(item, str):
            counts[item] = counts.get(item, 0) + int(slot.get("count", 0))
    return counts


def _what(recipe: Recipe, times: int) -> str:
    return recipe.title if times == 1 else f"{recipe.title} {times} times"


def _hint(ingredient: Ingredient, missing: int, counts: Mapping[str, int]) -> str:
    """Suggest crafting a missing ingredient first, when the inventory allows it."""

    names = [ingredient.label]
    if len(ingredient.items) == 1:
        names.append(short_name(ingredient.items[0]))
    for name in dict.fromkeys(names):
        for recipe in RECIPE_INDEX.get(name, ()):
            times = -(-missing // recipe.makes)
            try:
                plan_crafts(recipe, counts, times, hints=False)
            except MinecraftRemoteTargetError:
                continue
            call = f'mc.craft("{name}")' if times == 1 else f'mc.craft("{name}", count={times})'
            return f" Try {call} first."
    return ""


def plan_crafts(
    recipe: Recipe, counts: Mapping[str, int], times: int, *, hints: bool = True
) -> list[dict[str, str]]:
    """Choose one item for every recipe key, for each of ``times`` crafts.

    One craft never mixes kinds: all "planks" cells of one craft use the same
    plank type. Different crafts may use different kinds when one runs out.

    Raises:
        MinecraftRemoteTargetError: If the inventory does not hold enough.
            When a missing ingredient can be crafted from what the inventory
            holds, the message says how (``Try mc.craft("stick") first.``).
    """

    needs = recipe.needs()
    problems = []
    for key, need in needs.items():
        ingredient = recipe.keys[key]
        have = sum(counts.get(item, 0) for item in ingredient.items)
        if have < need * times:
            hint = _hint(ingredient, need * times - have, counts) if hints else ""
            problems.append(
                f"To craft {_what(recipe, times)} you need {need * times} {ingredient.label}. You have {have}.{hint}"
            )
    if problems:
        raise MinecraftRemoteTargetError(" ".join(problems))

    left = dict(counts)
    plan: list[dict[str, str]] = []
    for _ in range(times):
        choice: dict[str, str] = {}
        for key, need in needs.items():
            ingredient = recipe.keys[key]
            options = [item for item in ingredient.items if left.get(item, 0) >= need]
            if not options:
                raise MinecraftRemoteTargetError(
                    f"To craft {_what(recipe, times)} you need {need} {ingredient.label} of one kind for each craft. "
                    f"Your {ingredient.label} are different kinds, and there are not enough of any one kind."
                )
            previous = plan[-1][key] if plan else None
            pick = previous if previous in options else max(options, key=lambda item: left[item])
            choice[key] = pick
            left[pick] -= need
        plan.append(choice)
    return plan


def _describe(recipe: Recipe) -> str:
    return ", ".join(f"{need} {recipe.keys[key].label}" for key, need in recipe.needs().items())


def choose_recipe(
    recipes: tuple[Recipe, ...], counts: Mapping[str, int], times: int
) -> tuple[Recipe, list[dict[str, str]]]:
    """Return the first recipe the inventory can make ``times`` times, with its plan.

    Raises:
        MinecraftRemoteTargetError: If none of them works. The message explains
            the preferred recipe and names the ingredients of the others.
    """

    first_error: MinecraftRemoteTargetError | None = None
    for recipe in recipes:
        try:
            return recipe, plan_crafts(recipe, counts, times)
        except MinecraftRemoteTargetError as error:
            first_error = first_error or error
    assert first_error is not None
    if len(recipes) == 1:
        raise first_error
    others = " ".join(f"Another recipe for {recipe.title} uses {_describe(recipe)}." for recipe in recipes[1:])
    raise MinecraftRemoteTargetError(f"{first_error} {others}") from None


def craftable_now(inventory: Mapping[str, Any], pattern: str | None = None) -> list[str]:
    """Return the sorted names :func:`craft` could make once from ``inventory``.

    Only the ingredients are checked: recipes that need a crafting table are
    listed even when no table is near.
    """

    counts = _inventory_counts(inventory)
    names = []
    for name in recipe_names(pattern):
        for recipe in RECIPE_INDEX[name]:
            try:
                plan_crafts(recipe, counts, 1, hints=False)
            except MinecraftRemoteTargetError:
                continue
            names.append(name)
            break
    return names


# ---------------------------------------------------------------------------
# Menus
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class GridLayout:
    """Menu slot numbers of a crafting grid and the player's inventory in it."""

    kind: str
    container_id: Any
    result: int
    grid: tuple[int, ...]
    width: int
    storage: tuple[int, ...]

    def cell(self, row: int, column: int) -> int:
        return self.grid[row * self.width + column]


# (menu slot, expected container_slot) pairs that identify each menu.
# Inventory menu: 0 result, 1-4 grid, 5-8 armor, 9-35 main, 36-44 hotbar, 45 off-hand.
# Crafting table menu: 0 result, 1-9 grid, 10-36 main, 37-45 hotbar.
_INVENTORY_CHECKS = ((1, 0), (2, 1), (3, 2), (4, 3), (9, 9), (35, 35), (36, 0), (44, 8))
_TABLE_CHECKS = ((1, 0), (5, 4), (9, 8), (10, 9), (36, 35), (37, 0), (45, 8))


def read_layout(container: Mapping[str, Any], kind: str) -> GridLayout | None:
    """Return the grid layout when ``container`` is the expected menu, else ``None``."""

    slots = {int(slot["slot"]): slot for slot in container.get("slots", [])}
    if kind == "inventory":
        checks, grid, width, storage = _INVENTORY_CHECKS, range(1, 5), 2, range(9, 46)
    else:
        checks, grid, width, storage = _TABLE_CHECKS, range(1, 10), 3, range(10, 46)
    if len(slots) != 46 or 0 not in slots:
        return None
    for menu_slot, container_slot in checks:
        reported = slots[menu_slot].get("container_slot")
        if reported is not None and int(reported) != container_slot:
            return None
    return GridLayout(kind, container.get("container_id"), 0, tuple(grid), width, tuple(storage))


def _slot(container: Mapping[str, Any], number: int) -> Mapping[str, Any]:
    for slot in container.get("slots", []):
        if int(slot["slot"]) == number:
            return slot
    return {"slot": number, "empty": True}


def _holds(slot: Mapping[str, Any], item: str) -> bool:
    return not slot.get("empty") and slot.get("item") == item


def _stored(container: Mapping[str, Any], layout: GridLayout, item: str) -> int:
    return sum(
        int(_slot(container, number).get("count", 0))
        for number in layout.storage
        if _holds(_slot(container, number), item)
    )


def _raise_if_paused(state: Mapping[str, Any]) -> None:
    if state.get("pause_screen"):
        raise MinecraftRemotePauseError("Game is paused")


def nearest_table(mc: "MinecraftRemote", recipe: Recipe):
    tables = mc.find_nearby_blocks("crafting_table", radius=TABLE_SEARCH_RADIUS)
    if not tables:
        raise MinecraftRemoteTargetError(
            f"Crafting {recipe.name} needs a crafting table. "
            f"Place one within {TABLE_SEARCH_RADIUS} blocks and try again."
        )
    return tables[0]


def open_table(mc: "MinecraftRemote", table: Any) -> GridLayout:
    """Use a crafting table block and wait until its menu is active."""

    before = mc.container().get("container_id")
    mc.interact_block(table)
    deadline = time.monotonic() + OPEN_TIMEOUT
    while True:
        container = mc.container()
        if container.get("container_id") != before:
            layout = read_layout(container, "table")
            if layout is not None:
                return layout
        if time.monotonic() >= deadline:
            break
        time.sleep(POLL_SECONDS)
    raise MinecraftRemoteTargetError(
        "I could not open the crafting table. Walk a little closer to it and try again."
    )


def close_table(mc: "MinecraftRemote") -> bool:
    """Close the crafting table screen with the inventory key.

    Returns false, after a chat hint, when the screen is still open.
    """

    if mc.state().get("screen") != TABLE_SCREEN:
        return True
    try:
        if not mc.close_screen().get("screen"):
            return True
    except MinecraftRemotePauseError:
        raise
    except MinecraftRemoteError:
        # Older mods have no close_screen command: try the inventory key.
        mc.press("inventory", seconds=0.1)
    deadline = time.monotonic() + CLOSE_TIMEOUT
    while True:
        if mc.state().get("screen") != TABLE_SCREEN:
            return True
        if time.monotonic() >= deadline:
            break
        time.sleep(POLL_SECONDS)
    mc.chat("Crafting is done. Press Escape to close the crafting table.")
    return False


# ---------------------------------------------------------------------------
# Clicking
# ---------------------------------------------------------------------------

class _Grid:
    """Clicks one crafting grid and remembers what is on the mouse cursor."""

    def __init__(self, mc: "MinecraftRemote", layout: GridLayout) -> None:
        self.mc = mc
        self.layout = layout
        # Menu slot the cursor stack came from, while something is on the cursor.
        self.carried_from: int | None = None
        self.carried_item: str | None = None

    def container(self) -> dict[str, Any]:
        container = self.mc.container()
        if container.get("container_id") != self.layout.container_id:
            raise MinecraftRemoteTargetError(
                "The crafting screen closed while I was crafting. Stay near the crafting table and try again."
            )
        return container

    def grid_items(self, container: Mapping[str, Any]) -> list[int]:
        return [number for number in self.layout.grid if not _slot(container, number).get("empty")]

    def clear(self, *, strict: bool) -> None:
        """Shift-click every grid item back into the inventory."""

        container = self.container()
        for number in self.grid_items(container):
            container = self.mc.click_slot(number, click_type="quick_move")
        if strict and self.grid_items(self.container()):
            raise MinecraftRemoteTargetError(
                "The crafting grid has items in it and your inventory has no room for them. "
                "Make some space in your inventory and try again."
            )

    def put_back(self) -> None:
        """Put the cursor stack back into an inventory slot."""

        if self.carried_from is None:
            return
        container = self.mc.container()
        target = self.carried_from
        if not _slot(container, target).get("empty"):
            target = next(
                (
                    number for number in self.layout.storage
                    if _slot(container, number).get("empty")
                ),
                self.carried_from,
            )
        self.mc.click_slot(target)
        self.carried_from = None
        self.carried_item = None

    def fill(self, recipe: Recipe, choice: Mapping[str, str]) -> None:
        """Place one item from ``choice`` into every recipe cell."""

        cells: dict[str, list[int]] = {}
        for row_number, row in enumerate(recipe.rows):
            for column, char in enumerate(row):
                if char != " ":
                    cells.setdefault(char, []).append(self.layout.cell(row_number, column))

        container = self.container()
        for key, targets in cells.items():
            item = choice[key]
            remaining = list(targets)
            while remaining:
                source = next(
                    (number for number in self.layout.storage if _holds(_slot(container, number), item)),
                    None,
                )
                if source is None:
                    raise MinecraftRemoteTargetError(
                        f"I ran out of {short_name(item)} while filling the crafting grid."
                    )
                carried = int(_slot(container, source).get("count", 0))
                container = self.mc.click_slot(source)
                if _holds(_slot(container, source), item):
                    raise MinecraftRemoteTargetError(
                        f"Minecraft did not let me pick up the {short_name(item)}. Close any open screen and try again."
                    )
                self.carried_from, self.carried_item = source, item
                while remaining and carried > 0:
                    container = self.mc.click_slot(remaining.pop(0), button=1)
                    carried -= 1
                if carried > 0:
                    container = self.mc.click_slot(source)
                self.carried_from = self.carried_item = None

        for key, targets in cells.items():
            for number in targets:
                slot = _slot(container, number)
                if not _holds(slot, choice[key]) or int(slot.get("count", 0)) != 1:
                    raise MinecraftRemoteTargetError(
                        "The crafting grid did not fill the way I expected, so I took the items out again."
                    )

    def take_result(self, output: str) -> None:
        """Wait for ``output`` in the result slot and shift-click it into the inventory."""

        name = short_name(output)
        container = self.container()
        deadline = time.monotonic() + RESULT_TIMEOUT
        while not _holds(_slot(container, self.layout.result), output):
            if time.monotonic() >= deadline:
                raise MinecraftRemoteTargetError(
                    f"Minecraft did not make {name} from the items in the crafting grid, "
                    "so I took them out again."
                )
            time.sleep(POLL_SECONDS)
            container = self.container()

        before = _stored(container, self.layout, output)
        container = self.mc.click_slot(self.layout.result, click_type="quick_move")
        deadline = time.monotonic() + RESULT_TIMEOUT
        while _stored(container, self.layout, output) <= before:
            if time.monotonic() >= deadline:
                raise MinecraftRemoteTargetError(
                    f"I made {name}, but it did not go into your inventory. "
                    "Is your inventory full? Make some space and try again."
                )
            time.sleep(POLL_SECONDS)
            container = self.container()


def _cleanup_after_error(original: BaseException, *steps) -> None:
    """Run every cleanup step after ``original``.

    Cleanup errors never hide ``original``, except a pause: when the player
    opens the pause menu during cleanup, that pause is raised instead so the
    program stops the way it does everywhere else.
    """

    pause: MinecraftRemotePauseError | None = None
    for step in steps:
        try:
            step()
        except MinecraftRemotePauseError as error:
            pause = pause or error
        except Exception:
            pass
    if pause is not None and not isinstance(original, MinecraftRemotePauseError):
        raise pause from original


# ---------------------------------------------------------------------------
# Public entry points
# ---------------------------------------------------------------------------

def craft(mc: "MinecraftRemote", item: str, count: int = 1) -> dict[str, Any]:
    """Craft ``item`` ``count`` times. See :meth:`MinecraftRemote.craft`."""

    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be a whole number, 1 or more")
    recipes = find_recipes(item)

    state = mc.state()
    _raise_if_paused(state)
    recipe, plan = choose_recipe(recipes, _inventory_counts(mc.inventory()), count)

    screen = state.get("screen")
    if screen and screen not in (INVENTORY_SCREEN, TABLE_SCREEN):
        raise MinecraftRemoteTargetError("Close the open screen in Minecraft first, then try crafting again.")
    use_table = screen == TABLE_SCREEN or not recipe.fits_inventory_grid

    opened = False
    if use_table and screen != TABLE_SCREEN:
        layout = open_table(mc, nearest_table(mc, recipe))
        opened = True
    else:
        layout = read_layout(mc.container(), "table" if use_table else "inventory")
        if layout is None:
            raise MinecraftRemoteTargetError(
                "I do not understand the screen that is open in Minecraft. Close it and try crafting again."
            )

    grid = _Grid(mc, layout)
    output = recipe.output_for(plan[0])
    crafted = 0
    try:
        grid.clear(strict=True)
        for number, choice in enumerate(plan):
            if number:
                _raise_if_paused(mc.state())
            output = recipe.output_for(choice)
            grid.fill(recipe, choice)
            grid.take_result(output)
            crafted += 1
            # Some ingredients leave something behind (a milk bucket leaves a
            # bucket, a honey bottle a glass bottle): move it to the inventory.
            grid.clear(strict=True)
    except BaseException as error:
        steps = [grid.put_back, lambda: grid.clear(strict=False)]
        if opened:
            steps.append(lambda: close_table(mc))
        _cleanup_after_error(error, *steps)
        raise
    if opened:
        close_table(mc)

    total = _inventory_counts(mc.inventory()).get(output, 0)
    return {"item": output, "crafted": crafted, "count": total}
