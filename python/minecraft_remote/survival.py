"""Survival helpers: eating, smelting, sleeping, fighting, trading and more.

These methods are part of every :class:`~minecraft_remote.MinecraftRemote`
client, so programs call them as ``mc.eat()``, ``mc.smelt("raw_iron")`` and so
on. They are built from the same small commands as the rest of the client:
``state``, ``inventory``, ``container``, ``click_slot``, ``key``,
``interact_block``, ``interact_entity`` and a few newer ones (``advancements``,
``respawn``, ``menu_button``, ``select_trade``).

Every helper that waits has a time limit, and every wait stops with a pause
error when the player opens the pause menu with Escape.
"""

from __future__ import annotations

import difflib
import math
import re
import time
from typing import Any, Callable, Iterable, Mapping

from . import client as _client  # Errors are read at call time: client.py imports this module.
from .models import Entity, block_coordinates, full_id, name_matcher, short_name, tool_rank

# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------

# Hunger points each food fills (the food bar holds 20).
FOODS: dict[str, int] = {
    "rabbit_stew": 10, "cooked_beef": 8, "cooked_porkchop": 8, "pumpkin_pie": 8,
    "cooked_chicken": 6, "cooked_mutton": 6, "cooked_salmon": 6, "golden_carrot": 6,
    "mushroom_stew": 6, "beetroot_soup": 6, "suspicious_stew": 6, "honey_bottle": 6,
    "bread": 5, "cooked_cod": 5, "cooked_rabbit": 5, "baked_potato": 5,
    "apple": 4, "golden_apple": 4, "enchanted_golden_apple": 4, "chorus_fruit": 4, "rotten_flesh": 4,
    "beef": 3, "porkchop": 3, "rabbit": 3, "carrot": 3,
    "chicken": 2, "mutton": 2, "cod": 2, "salmon": 2, "melon_slice": 2, "sweet_berries": 2,
    "glow_berries": 2, "cookie": 2, "spider_eye": 2, "poisonous_potato": 2,
    "potato": 1, "beetroot": 1, "dried_kelp": 1, "tropical_fish": 1, "pufferfish": 1,
}
# Never picked by eat() on its own: they can make you sick (or teleport you).
RISKY_FOODS = frozenset({"rotten_flesh", "spider_eye", "poisonous_potato", "pufferfish", "chicken",
                         "suspicious_stew", "chorus_fruit"})
# Too precious to eat by accident.
SAVED_FOODS = frozenset({"golden_apple", "enchanted_golden_apple", "golden_carrot"})
# Minecraft lets you eat or drink these even with a full food bar.
ALWAYS_EDIBLE = frozenset({"golden_apple", "enchanted_golden_apple", "chorus_fruit", "honey_bottle",
                           "suspicious_stew", "milk_bucket"})

# Seconds to cook one item.
FURNACE_KINDS: dict[str, float] = {"furnace": 10.0, "blast_furnace": 5.0, "smoker": 5.0}

_TREE_WOODS = ("oak", "spruce", "birch", "jungle", "acacia", "dark_oak", "mangrove", "cherry", "pale_oak")
# How many items one piece of fuel smelts. Crimson and warped wood do not burn.
FUEL_VALUES: dict[str, float] = {
    "coal": 8, "charcoal": 8, "coal_block": 80, "blaze_rod": 12, "dried_kelp_block": 20,
    "lava_bucket": 100, "stick": 0.5, "bamboo": 0.25, "scaffolding": 0.25,
    "bamboo_planks": 1.5, "bamboo_block": 1.5, "stripped_bamboo_block": 1.5,
    "crafting_table": 1.5, "chest": 1.5, "bookshelf": 1.5, "ladder": 1.5,
}
for _wood in _TREE_WOODS:
    for _part in ("planks", "log", "wood"):
        FUEL_VALUES[f"{_wood}_{_part}"] = 1.5
    for _part in ("log", "wood"):
        FUEL_VALUES[f"stripped_{_wood}_{_part}"] = 1.5
    FUEL_VALUES[f"{_wood}_slab"] = 0.75
# The order smelt() tries fuels in when you do not choose one.
AUTO_FUELS = (
    ["coal", "charcoal"]
    + [f"{wood}_planks" for wood in _TREE_WOODS] + ["bamboo_planks"]
    + [f"{wood}_log" for wood in _TREE_WOODS] + [f"stripped_{wood}_log" for wood in _TREE_WOODS]
    + [f"{wood}_wood" for wood in _TREE_WOODS]
    + ["stick", "coal_block", "dried_kelp_block", "blaze_rod", "bamboo_block", "bamboo"]
)

# Logical inventory slots: 36 feet, 37 legs, 38 chest, 39 head, 40 off-hand.
SLOT_NAMES = {36: "feet", 37: "legs", 38: "chest", 39: "head", 40: "off-hand"}

PLAYER_INVENTORY_SCREEN = "InventoryScreen"

# Vanilla Java advancements (id without "minecraft:", English title). Minecraft
# only tells the game about advancements shown in the Advancements screen, so
# this table lets has_advancement() answer False for ones not shown yet.
KNOWN_ADVANCEMENTS: dict[str, str] = {
    "story/root": "Minecraft", "story/mine_stone": "Stone Age", "story/upgrade_tools": "Getting an Upgrade",
    "story/smelt_iron": "Acquire Hardware", "story/obtain_armor": "Suit Up", "story/lava_bucket": "Hot Stuff",
    "story/iron_tools": "Isn't It Iron Pick", "story/deflect_arrow": "Not Today, Thank You",
    "story/form_obsidian": "Ice Bucket Challenge", "story/mine_diamond": "Diamonds!",
    "story/enter_the_nether": "We Need to Go Deeper", "story/shiny_gear": "Cover Me with Diamonds",
    "story/enchant_item": "Enchanter", "story/cure_zombie_villager": "Zombie Doctor",
    "story/follow_ender_eye": "Eye Spy", "story/enter_the_end": "The End?",
    "nether/root": "Nether", "nether/return_to_sender": "Return to Sender",
    "nether/find_bastion": "Those Were the Days", "nether/obtain_ancient_debris": "Hidden in the Depths",
    "nether/fast_travel": "Subspace Bubble", "nether/find_fortress": "A Terrible Fortress",
    "nether/obtain_crying_obsidian": "Who is Cutting Onions?", "nether/distract_piglin": "Oh Shiny",
    "nether/ride_strider": "This Boat Has Legs", "nether/uneasy_alliance": "Uneasy Alliance",
    "nether/loot_bastion": "War Pigs", "nether/use_lodestone": "Country Lode, Take Me Home",
    "nether/netherite_armor": "Cover Me in Debris", "nether/get_wither_skull": "Spooky Scary Skeleton",
    "nether/obtain_blaze_rod": "Into Fire", "nether/charge_respawn_anchor": "Not Quite \"Nine\" Lives",
    "nether/ride_strider_in_overworld_lava": "Feels Like Home",
    "nether/explore_nether": "Hot Tourist Destinations", "nether/summon_wither": "Withering Heights",
    "nether/brew_potion": "Local Brewery", "nether/create_beacon": "Bring Home the Beacon",
    "nether/all_potions": "A Furious Cocktail", "nether/create_full_beacon": "Beaconator",
    "nether/all_effects": "How Did We Get Here?",
    "end/root": "The End", "end/kill_dragon": "Free the End", "end/dragon_egg": "The Next Generation",
    "end/enter_end_gateway": "Remote Getaway", "end/respawn_dragon": "The End... Again...",
    "end/dragon_breath": "You Need a Mint", "end/find_end_city": "The City at the End of the Game",
    "end/elytra": "Sky's the Limit", "end/levitate": "Great View From Up Here",
    "adventure/root": "Adventure", "adventure/voluntary_exile": "Voluntary Exile",
    "adventure/spyglass_at_parrot": "Is It a Bird?", "adventure/kill_a_mob": "Monster Hunter",
    "adventure/read_power_of_chiseled_bookshelf": "The Power of Books", "adventure/trade": "What a Deal!",
    "adventure/trim_with_any_armor_pattern": "Crafting a New Look",
    "adventure/honey_block_slide": "Sticky Situation", "adventure/ol_betsy": "Ol' Betsy",
    "adventure/lightning_rod_with_villager_no_fire": "Surge Protector",
    "adventure/fall_from_world_height": "Caves & Cliffs", "adventure/salvage_sherd": "Respecting the Remnants",
    "adventure/avoid_vibration": "Sneak 100", "adventure/sleep_in_bed": "Sweet Dreams",
    "adventure/hero_of_the_village": "Hero of the Village", "adventure/spyglass_at_ghast": "Is It a Balloon?",
    "adventure/throw_trident": "A Throwaway Joke", "adventure/shoot_arrow": "Take Aim",
    "adventure/kill_all_mobs": "Monsters Hunted", "adventure/totem_of_undying": "Postmortal",
    "adventure/summon_iron_golem": "Hired Help", "adventure/trade_at_world_height": "Star Trader",
    "adventure/trim_with_all_exclusive_armor_patterns": "Smithing with Style",
    "adventure/two_birds_one_arrow": "Two Birds, One Arrow",
    "adventure/whos_the_pillager_now": "Who's the Pillager Now?", "adventure/arbalistic": "Arbalistic",
    "adventure/craft_decorated_pot_using_only_sherds": "Careful Restoration",
    "adventure/adventuring_time": "Adventuring Time", "adventure/play_jukebox_in_meadows": "Sound of Music",
    "adventure/walk_on_powder_snow_with_leather_boots": "Light as a Rabbit",
    "adventure/spyglass_at_dragon": "Is It a Plane?", "adventure/very_very_frightening": "Very Very Frightening",
    "adventure/sniper_duel": "Sniper Duel", "adventure/bullseye": "Bullseye",
    "adventure/minecraft_trials_edition": "Minecraft: Trial(s) Edition",
    "adventure/under_lock_and_key": "Under Lock and Key", "adventure/revaulting": "Revaulting",
    "adventure/blowback": "Blowback", "adventure/who_needs_rockets": "Who Needs Rockets?",
    "adventure/crafters_crafting_crafters": "Crafters Crafting Crafters",
    "adventure/lighten_up": "Lighten Up", "adventure/overoverkill": "Over-Overkill",
    "adventure/kill_mob_near_sculk_catalyst": "It Spreads",
    "adventure/heart_transplanter": "Heart Transplanter",
    "husbandry/root": "Husbandry", "husbandry/safely_harvest_honey": "Bee Our Guest",
    "husbandry/breed_an_animal": "The Parrots and the Bats",
    "husbandry/allay_deliver_item_to_player": "You've Got a Friend in Me",
    "husbandry/ride_a_boat_with_a_goat": "Whatever Floats Your Goat!",
    "husbandry/tame_an_animal": "Best Friends Forever", "husbandry/make_a_sign_glow": "Glow and Behold!",
    "husbandry/fishy_business": "Fishy Business", "husbandry/silk_touch_nest": "Total Beelocation",
    "husbandry/tadpole_in_a_bucket": "Bukkit Bukkit", "husbandry/obtain_sniffer_egg": "Smells Interesting",
    "husbandry/plant_seed": "A Seedy Place", "husbandry/wax_on": "Wax On", "husbandry/wax_off": "Wax Off",
    "husbandry/bred_all_animals": "Two by Two", "husbandry/allay_deliver_cake_to_note_block": "Birthday Song",
    "husbandry/complete_catalogue": "A Complete Catalogue", "husbandry/tactical_fishing": "Tactical Fishing",
    "husbandry/leash_all_frog_variants": "When the Squad Hops into Town",
    "husbandry/feed_snifflet": "Little Sniffs", "husbandry/balanced_diet": "A Balanced Diet",
    "husbandry/obtain_netherite_hoe": "Serious Dedication",
    "husbandry/axolotl_in_a_bucket": "The Cutest Predator", "husbandry/froglights": "With Our Powers Combined!",
    "husbandry/plant_any_sniffer_seed": "Planting the Past",
    "husbandry/kill_axolotl_target": "The Healing Power of Friendship!",
    "husbandry/repair_wolf_armor": "Good as New", "husbandry/remove_wolf_armor": "Shear Brilliance",
    "husbandry/whole_pack": "The Whole Pack", "husbandry/place_dried_ghast_in_water": "Stay Hydrated!",
}


# ---------------------------------------------------------------------------
# Small result types
# ---------------------------------------------------------------------------

class Advancement(dict):
    """One advancement, as shown in the Advancements screen (press L).

    It is a dictionary with friendly attributes::

        adv = mc.advancement("Stone Age")
        adv.title        # "Stone Age"
        adv.done         # True or False
        adv.description  # "Mine Stone with your new Pickaxe"
        adv.remaining    # what is still missing, for example biome names
    """

    __slots__ = ()

    @property
    def id(self) -> str:
        """Full ID, for example ``"minecraft:story/mine_stone"``."""

        return str(self.get("id", ""))

    @property
    def name(self) -> str:
        """ID without ``minecraft:``, for example ``"story/mine_stone"``."""

        return short_name(self.id)

    @property
    def title(self) -> str:
        return str(self.get("title", ""))

    @property
    def description(self) -> str:
        return str(self.get("description", ""))

    @property
    def kind(self) -> str:
        """``"task"``, ``"goal"`` or ``"challenge"``."""

        return str(self.get("kind", "task"))

    @property
    def tab(self) -> str:
        """The tab it is on: ``"story"``, ``"nether"``, ``"end"``, ``"adventure"`` or ``"husbandry"``."""

        return self.name.split("/", 1)[0]

    @property
    def done(self) -> bool:
        return bool(self.get("done", False))

    @property
    def percent(self) -> float:
        """How much is done, from 0.0 to 1.0."""

        return float(self.get("percent", 1.0 if self.done else 0.0))

    @property
    def remaining(self) -> list[str]:
        """Steps still missing, such as the biomes left for Adventuring Time."""

        return [str(step) for step in self.get("remaining", [])]

    @property
    def completed(self) -> list[str]:
        return [str(step) for step in self.get("completed", [])]

    def __repr__(self) -> str:
        status = "done" if self.done else f"{round(self.percent * 100)}%"
        return f"Advancement({self.title!r}, {status})"

    __str__ = __repr__


class Trade(dict):
    """One villager trade from :meth:`SurvivalHelpers.open_trades`::

        trade.index         # number to pass to mc.trade()
        trade.cost          # "paper"
        trade.cost_count    # 24
        trade.cost_2        # second item, or None
        trade.result        # "emerald"
        trade.result_count  # 1
        trade.out_of_stock  # True when the villager needs to restock
    """

    __slots__ = ()

    index = property(lambda self: int(self["index"]))
    cost = property(lambda self: self.get("cost"))
    cost_count = property(lambda self: int(self.get("cost_count", 0)))
    cost_2 = property(lambda self: self.get("cost_2"))
    cost_2_count = property(lambda self: int(self.get("cost_2_count", 0)))
    result = property(lambda self: self.get("result"))
    result_count = property(lambda self: int(self.get("result_count", 0)))
    out_of_stock = property(lambda self: bool(self.get("out_of_stock", False)))

    def __repr__(self) -> str:
        cost = f"{self.cost_count} {self.cost}"
        if self.cost_2:
            cost += f" + {self.cost_2_count} {self.cost_2}"
        sold_out = ", sold out" if self.out_of_stock else ""
        return f"Trade({self.index}: {cost} -> {self.result_count} {self.result}{sold_out})"

    __str__ = __repr__


# ---------------------------------------------------------------------------
# Module helpers
# ---------------------------------------------------------------------------

def _target(message: str) -> Exception:
    return _client.MinecraftRemoteTargetError(message)


def similar_items_hint(wanted: str | Iterable[str], owned: Mapping[str, int]) -> str:
    """A sentence naming things you do have that look like the item you asked for.

    Starts with a space so it can be added to the end of an error message.
    Returns ``""`` when there is nothing useful to say.
    """

    counts: dict[str, int] = {}
    for item, count in owned.items():
        counts[short_name(str(item))] = counts.get(short_name(str(item)), 0) + int(count)
    if not counts:
        return " Your inventory is empty."
    names = [wanted] if isinstance(wanted, str) else list(wanted)
    scores: dict[str, float] = {}
    typos: set[str] = set()
    for raw in names:
        asked = short_name(str(raw)).casefold().strip()
        words = {word for word in re.split(r"[^a-z0-9]+", asked) if len(word) > 2}
        for have in counts:
            score = difflib.SequenceMatcher(None, asked.replace("*", ""), have).ratio()
            if score >= 0.85:
                typos.add(have)
            have_words = set(have.split("_"))
            shared = sum(
                1 for word in words
                if any(word == other or word.rstrip("s") == other.rstrip("s") for other in have_words)
            )
            if shared:
                score = max(score, 0.6) + 0.1 * shared
            scores[have] = max(scores.get(have, 0.0), score)
    ranked = sorted(scores, key=lambda have: (-scores[have], have))
    best = [have for have in ranked if scores[have] >= 0.6][:5]
    text = ""
    if best:
        listed = ", ".join(f"{have} ({counts[have]})" for have in best)
        text = f" Similar things you have: {listed}."
        if best[0] in typos:
            text = f' Did you mean "{best[0]}"?' + text
    if len(best) < 3:
        # Always offer a few choices: add the biggest stacks of other things.
        others = sorted((have for have in counts if have not in best), key=lambda have: (-counts[have], have))
        shown = others[: 6 - len(best)]
        if shown:
            listed = ", ".join(f"{have} ({counts[have]})" for have in shown)
            more = len(others) - len(shown)
            text += (" You also have: " if best else " You have: ") + listed
            text += f" and {more} other kinds of items." if more > 0 else "."
    return text


def _normal(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).casefold())


def _slot(container: Mapping[str, Any], number: int) -> Mapping[str, Any]:
    for slot in container.get("slots", []):
        if int(slot["slot"]) == number:
            return slot
    return {"slot": number, "empty": True}


def _count_at(container: Mapping[str, Any], number: int, item_id: str | None = None) -> int:
    slot = _slot(container, number)
    if slot.get("empty") or (item_id is not None and slot.get("item") != item_id):
        return 0
    return int(slot.get("count", 0))


def _stack(slot: Mapping[str, Any]) -> dict[str, Any] | None:
    if slot.get("empty") or not slot.get("item"):
        return None
    return {"item": short_name(str(slot["item"])), "count": int(slot.get("count", 0))}


def _player_slots(container: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    """The player's 36 inventory slots, which are always the last ones of a menu."""

    slots = sorted(container.get("slots", []), key=lambda slot: int(slot["slot"]))
    return slots[-36:]


def _menu_kind(container: Mapping[str, Any]) -> str:
    if "kind" not in container:
        raise _client.MinecraftRemoteCommandError(
            "The Minecraft Remote mod in your game is too old for this. "
            "Close Minecraft, run: uv run minecraft-remote install, then start Minecraft again.",
            code="mod_too_old",
        )
    return str(container["kind"])


def _equip_slot(name: str) -> int | None:
    """Logical inventory slot an item is worn in, or None."""

    if name.endswith("_boots"):
        return 36
    if name.endswith("_leggings"):
        return 37
    if name.endswith("_chestplate") or name == "elytra":
        return 38
    if name.endswith(("_helmet", "_head", "_skull")) or name == "carved_pumpkin":
        return 39
    if name in ("shield", "totem_of_undying"):
        return 40
    return None


def _cooldown(item_id: str | None) -> float:
    """Seconds until a weapon hits at full strength again."""

    name = short_name(item_id or "")
    if name.endswith("_sword"):
        return 0.65
    if name.endswith("_axe"):
        return {"wooden": 1.25, "stone": 1.25, "iron": 1.15}.get(name.split("_", 1)[0], 1.0)
    if name == "trident":
        return 1.15
    if name == "mace":
        return 1.7
    return 0.3


def _cleanup(original: BaseException, *steps: Callable[[], Any]) -> None:
    """Run cleanup steps after an error. A pause during cleanup still stops the program."""

    pause = None
    for step in steps:
        try:
            step()
        except _client.MinecraftRemotePauseError as error:
            pause = pause or error
        except Exception:
            pass
    if pause is not None and not isinstance(original, _client.MinecraftRemotePauseError):
        raise pause from original


def _plural(count: int, word: str) -> str:
    return f"{count} {word}"


# ---------------------------------------------------------------------------
# The mixin
# ---------------------------------------------------------------------------

class SurvivalHelpers:
    """Survival methods of :class:`~minecraft_remote.MinecraftRemote`."""

    __slots__ = ()

    # -- shared steps -------------------------------------------------------

    def _alive_state(self) -> dict[str, Any]:
        state = self.state()
        self._raise_if_paused(state)
        if state.get("alive") is False:
            raise _target("You died. Call mc.respawn() to go on.")
        return state

    @staticmethod
    def _creative(state: Mapping[str, Any]) -> bool:
        return state.get("game_mode") in ("creative", "spectator")

    def _owned(self) -> dict[str, int]:
        """Item counts in the hotbar and main inventory (not armor or off-hand)."""

        counts: dict[str, int] = {}
        for slot in self.inventory().get("slots", []):
            if slot.get("empty") or int(slot.get("slot", 99)) > 35 or not isinstance(slot.get("item"), str):
                continue
            counts[slot["item"]] = counts.get(slot["item"], 0) + int(slot.get("count", 0))
        return counts

    @staticmethod
    def _pick_owned(item: str | Iterable[str], owned: Mapping[str, int]) -> str | None:
        matches = name_matcher(item)
        found = [name for name in owned if matches(name)]
        if not found:
            return None
        return min(found, key=lambda name: (tool_rank(name), -owned[name]))

    def _let_go(self, key: str) -> None:
        try:
            self.key(key, False)
        except _client.MinecraftRemotePauseError:
            pass  # The mod already let go of every key when the game paused.

    def _held_item(self) -> str | None:
        inventory = self.inventory()
        selected = int(inventory.get("selected_hotbar", 0))
        for slot in inventory.get("slots", []):
            if int(slot.get("slot", -1)) == selected and not slot.get("empty"):
                return str(slot.get("item"))
        return None

    def _open_block_menu(self, block: Any, kinds: Iterable[str], label: str, timeout: float) -> dict[str, Any]:
        """Right-click a block and wait until its menu (one of ``kinds``) is open."""

        kinds = tuple(kinds)
        before = self.container().get("container_id")
        self.interact_block(block)
        deadline = time.monotonic() + timeout
        while True:
            container = self.container()
            if container.get("container_id") != before and _menu_kind(container) in kinds:
                return container
            if time.monotonic() >= deadline:
                raise _target(f"The {label} did not open. Stand closer, with nothing in between, and try again.")
            self._raise_if_paused(self.state())
            time.sleep(0.05)

    def _same_menu(self, container_id: Any, what: str) -> dict[str, Any]:
        container = self.container()
        if container.get("container_id") != container_id:
            raise _target(f"The {what} screen closed while I was using it. Stay close and try again.")
        return container

    def _take_out(self, container_id: Any, *numbers: int) -> None:
        """Shift-click menu slots back into the inventory."""

        container = self.container()
        if container.get("container_id") != container_id:
            return
        for number in numbers:
            if not _slot(container, number).get("empty"):
                container = self.click_slot(number, click_type="quick_move")

    def _move_into(self, container: dict[str, Any], item_id: str, amount: int, target: int) -> tuple[dict[str, Any], int]:
        """Move exactly ``amount`` items from the player's slots into menu slot ``target``."""

        moved = 0
        while moved < amount:
            sources = [
                slot for slot in _player_slots(container)
                if not slot.get("empty") and slot.get("item") == item_id
            ]
            if not sources:
                break
            source = int(sources[0]["slot"])
            carried = int(sources[0].get("count", 0))
            before = _count_at(container, target, item_id)
            container = self.click_slot(source)
            left = amount - moved
            if left >= carried:
                container = self.click_slot(target)
            else:
                for _ in range(left):
                    container = self.click_slot(target, button=1)
            placed = _count_at(container, target, item_id) - before
            if placed < carried:
                container = self.click_slot(source)  # Put the rest back where it was.
            if placed <= 0:
                break
            moved += placed
        return container, moved

    def _entity_id(self, entity: int | Mapping[str, Any]) -> tuple[int, str]:
        if isinstance(entity, Mapping):
            name = short_name(str(entity.get("type") or entity.get("entity_type") or "creature"))
            if "entity_id" in entity:
                return int(entity["entity_id"]), name
            return int(entity["id"]), name
        if entity is None:
            raise TypeError(
                "got None instead of a creature. A search such as nearest_entity() returns None "
                "when it finds nothing, so check the result first."
            )
        return int(entity), "creature"

    def _find_entity(self, entity_id: int, radius: float = 16.0) -> Entity | None:
        return next((found for found in self.scan_entities(radius=radius) if found.entity_id == entity_id), None)

    def _aim_at_entity(self, entity: Entity) -> bool:
        """Turn to the entity and check that it is under the crosshair."""

        for height in (0.5, 0.9, 0.25, 1.4):
            self.look_at(entity.x, entity.y + height, entity.z, center=False, seconds=0.15)
            target = self.looking_at
            if target.get("type") == "entity" and int(target.get("entity_id", -1)) == entity.entity_id:
                return True
        return False

    # -- 1. advancements ------------------------------------------------------

    def advancements(self) -> list[Advancement]:
        """Return the advancements shown in the Advancements screen, sorted by title::

            for adv in mc.advancements():
                print(adv.title, adv.done)

        Minecraft only shares the advancements you can see in that screen
        (press L): the ones you have and the next few after them.
        """

        result = self.call("advancements")
        found = [Advancement(item) for item in result.get("advancements", [])]
        found.sort(key=lambda adv: adv.title.casefold())
        return found

    def advancement(self, name: str) -> Advancement:
        """Find one advancement by its title or its ID::

            adv = mc.advancement("Stone Age")
            print(adv.done, adv.description)

        Capital letters and punctuation do not matter, so ``"isnt it iron pick"``
        works too. An advancement that is not shown in the Advancements screen
        yet comes back with ``done`` False and ``visible`` False.

        Raises:
            MinecraftRemoteTargetError: If no advancement has that name. The
                message suggests close names.
        """

        wanted = _normal(name)
        bare = _normal(short_name(str(name)))
        reported = self.advancements()
        for adv in reported:
            if wanted in (_normal(adv.title), _normal(adv.id)) or bare == _normal(adv.name):
                return adv
        for adv_id, title in KNOWN_ADVANCEMENTS.items():
            if wanted == _normal(title) or bare == _normal(adv_id):
                return Advancement({
                    "id": f"minecraft:{adv_id}", "title": title, "description": "", "done": False,
                    "percent": 0.0, "remaining": [], "completed": [], "visible": False,
                })
        titles = sorted({adv.title for adv in reported} | set(KNOWN_ADVANCEMENTS.values()))
        by_key = {title.casefold(): title for title in titles}
        close = difflib.get_close_matches(str(name).casefold(), list(by_key), n=3, cutoff=0.6)
        message = f'I do not know an advancement called "{name}".'
        if close:
            message += " Did you mean " + " or ".join(f'"{by_key[key]}"' for key in close) + "?"
        message += " Try mc.advancements() to see the list."
        raise _target(message)

    def has_advancement(self, name: str) -> bool:
        """Return True when you have the advancement::

            if mc.has_advancement("Stone Age"):
                mc.chat("You can mine stone!")
        """

        return self.advancement(name).done

    def advancements_left(self) -> list[Advancement]:
        """Return the shown advancements you do not have yet, sorted by title::

            for adv in mc.advancements_left():
                print(adv.title, "-", adv.description)
        """

        return [adv for adv in self.advancements() if not adv.done]

    # -- 2. properties ----------------------------------------------------------

    @property
    def dimension(self) -> str:
        """Where you are: ``"overworld"``, ``"the_nether"`` or ``"the_end"``.

        ::

            if mc.dimension == "the_nether":
                mc.chat("It is hot here")
        """

        return short_name(str(self._state_value("dimension")))

    @property
    def biome(self) -> str:
        """The biome at your feet, such as ``"plains"`` or ``"desert"``."""

        return short_name(str(self._state_value("biome")))

    @property
    def light(self) -> int:
        """Light level at your feet, from 0 (dark) to 15. Monsters appear at 0."""

        return int(self._state_value("light"))

    @property
    def is_alive(self) -> bool:
        """False after you die, until :meth:`respawn`."""

        return bool(self._state_value("alive"))

    @property
    def is_in_water(self) -> bool:
        """True while you touch water."""

        return bool(self._state_value("in_water"))

    @property
    def is_in_lava(self) -> bool:
        """True while you touch lava. Get out fast."""

        return bool(self._state_value("in_lava"))

    @property
    def is_on_fire(self) -> bool:
        """True while you burn. Water puts the fire out."""

        return bool(self._state_value("on_fire"))

    @property
    def health(self) -> float:
        """Your health: 20 is full (ten hearts), 0 is dead::

            if mc.health < 10:
                mc.eat()
        """

        return float(self._state_value("health"))

    @property
    def food(self) -> int:
        """Your food bar: 20 is full, 0 is starving."""

        return int(self._state_value("food"))

    @property
    def is_hungry(self) -> bool:
        """True when the food bar is not full, so you can eat::

            if mc.is_hungry:
                mc.eat()
        """

        return self.food < 20

    @property
    def xp_level(self) -> int:
        """Your experience level, the green number above the hotbar."""

        return int(self._state_value("experience_level"))

    # -- 13. waiting ------------------------------------------------------------

    def wait_until(self, condition: Callable[[], Any], timeout: float = 60.0, every: float = 0.5) -> Any:
        """Wait until something becomes true, but never longer than ``timeout`` seconds::

            if mc.wait_until(lambda: mc.is_day, timeout=300):
                mc.chat("Good morning")

        Args:
            condition: A function with no arguments, often a ``lambda``. It is
                called again and again until it returns something true.
            timeout: The most seconds to wait.
            every: Seconds between two checks.

        Returns:
            What ``condition`` returned once it was true, or False when the
            time ran out.

        Raises:
            MinecraftRemotePauseError: If the pause menu opens while waiting.
        """

        if not callable(condition):
            raise TypeError("wait_until() needs a function, for example: mc.wait_until(lambda: mc.is_day)")
        deadline = time.monotonic() + max(0.0, float(timeout))
        while True:
            result = condition()
            if result:
                return result
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return False
            self.wait(min(max(0.05, float(every)), remaining))

    # -- 8. dying -------------------------------------------------------------

    def respawn(self, *, timeout: float = 5.0) -> bool:
        """Press "Respawn" after you died::

            if not mc.is_alive:
                mc.respawn()

        Returns:
            True when you were dead and came back, False when you were alive.

        Raises:
            MinecraftRemoteTimeoutError: If Minecraft did not bring you back in time.
        """

        if not self.call("respawn").get("respawned"):
            return False
        deadline = time.monotonic() + timeout
        while True:
            if self.state().get("alive", True):
                return True
            if time.monotonic() >= deadline:
                raise _client.MinecraftRemoteTimeoutError(
                    "Minecraft did not bring you back to life in time. Click Respawn in the game."
                )
            time.sleep(0.1)

    # -- 3. eating --------------------------------------------------------------

    def eat(self, item: str | None = None, *, timeout: float = 4.0) -> dict[str, Any]:
        """Eat something from your inventory::

            mc.eat()          # eats the best food you have
            mc.eat("bread")

        Without a name, food that can make you sick (rotten flesh, raw
        chicken, spider eyes) and golden food are left alone.

        Returns:
            ``{"item": "bread", "food": 17, "health": 20.0}``: what you ate,
            then your food bar and health afterwards.

        Raises:
            MinecraftRemoteTargetError: If you have no food, or your food bar
                is already full.
            MinecraftRemoteTimeoutError: If nothing was eaten in time.
        """

        state = self._alive_state()
        if state.get("screen"):
            raise _target("Close the open screen first, then eat. mc.close_screen() does that.")
        food = int(state.get("food", 20))
        owned = self._owned()
        if item is None:
            item_id = self._best_food(owned, food)
        else:
            item_id = self._pick_owned(item, owned)
            if item_id is None:
                raise _target(f"You have no {item} in your inventory." + similar_items_hint(item, owned if isinstance(owned, Mapping) else self._owned()))
        name = short_name(item_id)
        if self._creative(state) and name in FOODS:
            raise _target("In creative mode you never get hungry, so you do not need to eat.")
        if food >= 20 and name not in ALWAYS_EDIBLE:
            raise _target(
                f"You are not hungry: your food bar is full (20 of 20). "
                f"Minecraft only lets you eat {name} when the food bar is not full."
            )
        self.hold(item_id)
        before = self.count(item_id)
        try:
            self.key("use", True)
            deadline = time.monotonic() + timeout
            while True:
                time.sleep(0.15)
                state = self.state()
                self._raise_if_paused(state)
                if int(state.get("food", food)) > food or self.count(item_id) < before:
                    break
                if time.monotonic() >= deadline:
                    raise _client.MinecraftRemoteTimeoutError(
                        f"I held the {name} to your mouth for {timeout:g} seconds, but nothing was eaten. "
                        "Is a block or a creature right in front of you? Turn away from it and try again."
                    )
        finally:
            self._let_go("use")
        state = self.wait(0.1)
        return {"item": name, "food": int(state.get("food", 0)), "health": float(state.get("health", 0.0))}

    @staticmethod
    def _best_food(owned: Mapping[str, int], food: int) -> str:
        safe = {
            item: FOODS[short_name(item)] for item in owned
            if short_name(item) in FOODS and short_name(item) not in RISKY_FOODS | SAVED_FOODS
        }
        if safe:
            # The smallest food that fills the bar, so nothing is wasted; else the biggest.
            need = 20 - food
            filling = [item for item, points in safe.items() if points >= need]
            if filling:
                return min(filling, key=lambda item: (safe[item], item))
            return max(safe, key=lambda item: (safe[item], item))
        other = sorted(short_name(item) for item in owned if short_name(item) in FOODS)
        if other:
            raise _target(
                f"You only have food that is risky or precious: {', '.join(other)}. "
                f'If you really want to, eat it by name, for example mc.eat("{other[0]}").'
            )
        raise _target("You have no food in your inventory. Bread, cooked meat, apples and carrots are good food.")

    # -- 4. dropping ------------------------------------------------------------

    def drop(self, item: str | Iterable[str], count: int | str = 1) -> int:
        """Throw items out of your inventory onto the ground::

            mc.drop("dirt")              # one dirt
            mc.drop("dirt", 10)
            mc.drop("dirt", count="all")

        Returns:
            How many items were dropped.

        Raises:
            MinecraftRemoteTargetError: If you do not have enough of the item.
        """

        everything = count == "all"
        if not everything and (isinstance(count, bool) or not isinstance(count, int) or count < 1):
            raise ValueError('count must be a whole number, 1 or more, or "all"')
        state = self._alive_state()
        container = self.container()
        if (state.get("screen") and state.get("screen") != PLAYER_INVENTORY_SCREEN) or int(
            container.get("container_id", 0)
        ) != 0:
            raise _target("Close the open screen first (mc.close_screen()), then drop items.")
        matches = name_matcher(item)
        # Player menu: 9-35 main inventory, 36-44 hotbar.
        slots = [
            slot for slot in container.get("slots", [])
            if 9 <= int(slot["slot"]) <= 44 and not slot.get("empty") and matches(slot.get("item"))
        ]
        wanted_name = item if isinstance(item, str) else " or ".join(item)
        if not slots:
            raise _target(f"You have no {wanted_name} in your inventory." + similar_items_hint(item, self._owned()))
        total = sum(int(slot.get("count", 0)) for slot in slots)
        wanted = total if everything else int(count)
        if wanted > total:
            raise _target(f"You want to drop {wanted} {wanted_name}, but you have only {total}.")
        slots.sort(key=lambda slot: int(slot.get("count", 0)))
        dropped = 0
        for slot in slots:
            left = wanted - dropped
            if left <= 0:
                break
            number, item_id, have = int(slot["slot"]), str(slot["item"]), int(slot.get("count", 0))
            if left >= have:
                after = self.click_slot(number, button=1, click_type="throw")
            else:
                after = container
                for _ in range(left):
                    after = self.click_slot(number, button=0, click_type="throw")
            dropped += have - _count_at(after, number, item_id)
        return dropped

    # -- 5. armor -----------------------------------------------------------------

    def equip(self, item: str) -> dict[str, Any]:
        """Put on armor, an elytra, or a shield::

            mc.equip("iron_helmet")
            mc.equip("*_chestplate")    # the best chestplate you have
            mc.equip("shield")          # goes into your off-hand

        Something you already wear is swapped back into your inventory.

        Returns:
            ``{"item": "iron_helmet", "slot": "head"}``.

        Raises:
            MinecraftRemoteTargetError: If you do not have it, or it is not
                something you can wear.
        """

        state = self._alive_state()
        matches = name_matcher(item)
        inventory = self.inventory().get("slots", [])
        owned = [
            slot for slot in inventory
            if not slot.get("empty") and matches(slot.get("item")) and int(slot["slot"]) <= 35
        ]
        if not owned:
            worn = next(
                (slot for slot in inventory if not slot.get("empty") and matches(slot.get("item"))
                 and int(slot["slot"]) in SLOT_NAMES), None,
            )
            if worn is not None:
                return {"item": short_name(str(worn["item"])), "slot": SLOT_NAMES[int(worn["slot"])]}
            raise _target(f"You have no {item} in your inventory." + similar_items_hint(item, owned if isinstance(owned, Mapping) else self._owned()))
        owned.sort(key=lambda slot: (tool_rank(str(slot["item"])), int(slot["slot"])))
        chosen = owned[0]
        item_id = str(chosen["item"])
        name = short_name(item_id)
        target = _equip_slot(name)
        if target is None:
            raise _target(
                f"{name} is not something you can wear. You can equip helmets, chestplates, leggings, "
                "boots, an elytra, a carved pumpkin, a shield, or a totem of undying."
            )
        if state.get("screen"):
            raise _target("Close the open screen first (mc.close_screen()), then equip.")
        if target == 40:
            source = int(chosen["slot"])
            menu_slot = 36 + source if source <= 8 else source
            self.click_slot(menu_slot, button=40, click_type="swap")  # 40 = the off-hand
        else:
            self.hold(item_id)
            self.use()  # A right-click with armor puts it on.
        deadline = time.monotonic() + 1.5
        tried_shift = False
        while True:
            slots = {int(slot["slot"]): slot for slot in self.inventory().get("slots", [])}
            if slots.get(target, {}).get("item") == item_id:
                return {"item": name, "slot": SLOT_NAMES[target]}
            if not tried_shift and target != 40 and slots.get(target, {}).get("empty", True):
                # Some things (a carved pumpkin) are not put on by a right-click,
                # but a shift-click in the inventory moves them to an empty armor slot.
                tried_shift = True
                held = next(
                    (number for number, slot in slots.items() if number <= 35 and slot.get("item") == item_id),
                    None,
                )
                if held is not None:
                    self.click_slot(36 + held if held <= 8 else held, click_type="quick_move")
                    continue
            if time.monotonic() >= deadline:
                raise _target(f"Minecraft did not put on the {name}. Close any open screen and try again.")
            time.sleep(0.1)

    # -- 6. furnaces --------------------------------------------------------------

    def _find_furnace(self, furnace: Any) -> Any:
        kinds = list(FURNACE_KINDS)
        if isinstance(furnace, str):
            kind = short_name(full_id(furnace))
            if kind not in FURNACE_KINDS:
                raise ValueError('furnace must be "furnace", "blast_furnace", "smoker", a block, or a position')
            kinds = [kind]
        elif furnace is not None:
            return furnace
        found = self.nearest_block(kinds, radius=4)
        if found is not None:
            return found
        owned = self._owned()
        for kind in kinds:
            if owned.get(f"minecraft:{kind}"):
                return self.place_nearby(kind)
        label = " or ".join(kind.replace("_", " ") for kind in kinds)
        raise _target(
            f"There is no {label} within 4 blocks, and you have none to place. "
            'Craft a furnace with mc.craft("furnace") (8 cobblestone and a crafting table).'
        )

    def open_furnace(self, furnace: Any = None, *, timeout: float = 3.0) -> dict[str, Any]:
        """Open the nearest furnace, blast furnace or smoker within 4 blocks::

            mc.open_furnace()
            print(mc.furnace_state())
            mc.close_screen()

        When none is near and you carry one, it is placed next to you first.

        Args:
            furnace: A block or position, or ``"blast_furnace"`` / ``"smoker"``
                for the nearest of that kind. Leave it out for any.

        Returns:
            The same as :meth:`furnace_state`.
        """

        self._alive_state()
        container = self.container()
        if container.get("kind") not in FURNACE_KINDS:
            container = self._open_block_menu(self._find_furnace(furnace), FURNACE_KINDS, "furnace", timeout)
        return self._furnace_info(container)

    def furnace_state(self) -> dict[str, Any]:
        """Describe the open furnace::

            {"kind": "furnace", "input": {"item": "raw_iron", "count": 3},
             "fuel": {"item": "coal", "count": 1}, "output": None,
             "lit": True, "progress": 0.4}

        ``progress`` goes from 0.0 to 1.0 while one item cooks.
        """

        container = self.container()
        if container.get("kind") not in FURNACE_KINDS:
            raise _target("No furnace is open. Call mc.open_furnace() first.")
        return self._furnace_info(container)

    @staticmethod
    def _furnace_info(container: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "kind": container.get("kind"),
            "input": _stack(_slot(container, 0)),
            "fuel": _stack(_slot(container, 1)),
            "output": _stack(_slot(container, 2)),
            "lit": container.get("lit"),
            "progress": container.get("cook_progress"),
        }

    @staticmethod
    def _plan_fuel(owned: Mapping[str, int], needed: float, fuel: str | None, item_id: str) -> tuple[str, int]:
        """Choose a fuel and how many pieces burn long enough for ``needed`` items."""

        if fuel is not None:
            fuel_id = SurvivalHelpers._pick_owned(fuel, owned)
            if fuel_id is None:
                raise _target(f"You have no {fuel} to use as fuel." + similar_items_hint(fuel, owned))
            value = FUEL_VALUES.get(short_name(fuel_id))
            if not value:
                raise _target(f"{short_name(fuel_id)} does not burn in a furnace. Coal, charcoal, planks, logs and sticks do.")
            pieces = math.ceil(needed / value)
            if owned[fuel_id] < pieces:
                raise _target(
                    f"To smelt {math.ceil(needed)} items you need {pieces} {short_name(fuel_id)}. "
                    f"You have {owned[fuel_id]}."
                )
            return fuel_id, pieces
        options = [f"minecraft:{name}" for name in AUTO_FUELS if owned.get(f"minecraft:{name}") and f"minecraft:{name}" != item_id]
        for fuel_id in options:
            pieces = math.ceil(needed / FUEL_VALUES[short_name(fuel_id)])
            if owned[fuel_id] >= pieces:
                return fuel_id, pieces
        if not options:
            raise _target("You have no fuel. Coal, charcoal, planks, logs and sticks burn in a furnace.")
        best = max(options, key=lambda fuel_id: owned[fuel_id] * FUEL_VALUES[short_name(fuel_id)])
        pieces = math.ceil(needed / FUEL_VALUES[short_name(best)])
        raise _target(
            f"You do not have enough fuel of one kind. Smelting {math.ceil(needed)} items needs "
            f"{pieces} {short_name(best)}, and you have {owned[best]}. Smelt fewer, or get more coal."
        )

    def smelt(
        self,
        item: str,
        count: int = 1,
        *,
        fuel: str | None = None,
        furnace: Any = None,
        timeout: float | None = None,
    ) -> int:
        """Smelt or cook items in a furnace and take the results::

            mc.smelt("raw_iron", 3)                  # iron ingots
            mc.smelt("beef", 2, furnace="smoker")
            mc.smelt("cobblestone", fuel="oak_planks")

        The nearest furnace, blast furnace or smoker within 4 blocks is used.
        If there is none and you carry one, it is placed next to you. Fuel is
        picked from your inventory (coal first, then planks, logs, sticks)
        unless you choose one. A furnace needs about 10 seconds per item, a
        blast furnace or smoker 5.

        Returns:
            How many results went into your inventory.

        Raises:
            MinecraftRemoteTargetError: If items, fuel or a furnace are
                missing, or the furnace cannot smelt that item.
            MinecraftRemoteTimeoutError: If it took longer than ``timeout``.
        """

        if isinstance(count, bool) or not isinstance(count, int) or count < 1:
            raise ValueError("count must be a whole number, 1 or more")
        self._alive_state()
        owned = self._owned()
        item_id = self._pick_owned(item, owned)
        if item_id is None:
            raise _target(f"You have no {item} to smelt." + similar_items_hint(item, owned))
        name = short_name(item_id)
        if owned[item_id] < count:
            raise _target(f"To smelt {count} {name} you need {count} of them. You have {owned[item_id]}.")
        if fuel is None:
            self._plan_fuel(owned, count, None, item_id)  # Complain about fuel before walking anywhere.

        container = self.container()
        opened = container.get("kind") not in FURNACE_KINDS
        if opened:
            container = self._open_block_menu(self._find_furnace(furnace), FURNACE_KINDS, "furnace", 3.0)
        container_id = container.get("container_id")
        seconds = FURNACE_KINDS[str(container.get("kind"))]

        def finish() -> None:
            self._take_out(container_id, 0, 2, 1)
            if opened:
                self.close_screen()

        taken = 0
        try:
            self._take_out(container_id, 2, 0, 1)
            fuel_id, pieces = self._plan_fuel(self._owned(), count, fuel, item_id)
            container = self._same_menu(container_id, "furnace")
            container, moved = self._move_into(container, item_id, count, 0)
            if moved < count:
                raise _target(f"I could only put {moved} of {count} {name} into the furnace.")
            container, moved = self._move_into(container, fuel_id, pieces, 1)
            if moved < pieces:
                raise _target(f"The furnace did not take {short_name(fuel_id)} as fuel.")

            started = time.monotonic()
            deadline = started + (timeout if timeout is not None else count * seconds + 15.0)
            unlit_since: float | None = None
            while True:
                self._alive_state()
                container = self._same_menu(container_id, "furnace")
                if not _slot(container, 2).get("empty"):
                    have = _count_at(container, 2)
                    container = self.click_slot(2, click_type="quick_move")
                    got = have - _count_at(container, 2)
                    if got <= 0:
                        raise _target("Your inventory is full, so I cannot take the results. Make some space.")
                    taken += got
                if taken >= count or _slot(container, 0).get("empty") and _slot(container, 2).get("empty"):
                    break
                now = time.monotonic()
                if container.get("lit") is False:
                    unlit_since = unlit_since or now
                    if now - unlit_since > 2.5:
                        raise _target(self._furnace_problem(container, name, taken, count))
                else:
                    unlit_since = None
                if now >= deadline:
                    raise _client.MinecraftRemoteTimeoutError(
                        f"Smelting took too long. I smelted {taken} of {count} {name} and took the rest back."
                    )
                time.sleep(0.5)
        except BaseException as error:
            _cleanup(error, finish)
            raise
        finish()
        return taken

    @staticmethod
    def _furnace_problem(container: Mapping[str, Any], name: str, taken: int, count: int) -> str:
        done = f"I smelted {taken} of {count}, and took the rest back."
        if _slot(container, 1).get("empty"):
            return f"The furnace ran out of fuel. {done}"
        kind = container.get("kind")
        if kind == "smoker":
            return f"A smoker only cooks food, and {name} is not food it can cook. Use a furnace."
        if kind == "blast_furnace":
            return f"A blast furnace only smelts ores, raw metal and armor, not {name}. Use a furnace."
        return f"The furnace does not burn: Minecraft cannot smelt {name}. {done}"

    # -- 7. sleeping --------------------------------------------------------------

    def sleep_in_bed(self, bed: Any = None, *, timeout: float = 20.0) -> dict[str, Any]:
        """Sleep in the nearest bed until morning::

            if not mc.is_day:
                mc.sleep_in_bed()

        Sleeping also makes the bed your new spawn point.

        Args:
            bed: A bed block or position. Leave it out for the nearest bed
                within 4 blocks.
            timeout: The most seconds to wait for morning.

        Returns:
            ``{"slept": True, "clock": "06:00", "morning": True}``.

        Raises:
            MinecraftRemoteTargetError: If you cannot sleep. The message says
                the usual reason.
        """

        state = self._alive_state()
        dimension = short_name(str(state.get("dimension", "minecraft:overworld")))
        if dimension != "overworld":
            where = {"the_nether": "the Nether", "the_end": "the End"}.get(dimension, dimension)
            raise _target(f"Beds explode in {where}. Only sleep in the Overworld.")
        if bed is None:
            bed = self.nearest_block("*_bed", radius=4)
            if bed is None:
                raise _target("There is no bed within 4 blocks. Walk to a bed first, or place one.")
        self.interact_block(bed)
        deadline = time.monotonic() + 1.5
        while not state.get("sleeping"):
            if time.monotonic() >= deadline:
                raise _target(self._why_no_sleep(state, bed))
            time.sleep(0.1)
            state = self.state()
            self._raise_if_paused(state)
        deadline = time.monotonic() + timeout
        while state.get("sleeping") and time.monotonic() < deadline:
            state = self.wait(0.5)
        ticks = int(state.get("time_of_day", 0))
        minutes = (ticks * 60) // 1000
        clock = f"{(6 + minutes // 60) % 24:02d}:{minutes % 60:02d}"
        return {"slept": True, "clock": clock, "morning": ticks < 12000 and not state.get("sleeping")}

    def _why_no_sleep(self, state: Mapping[str, Any], bed: Any) -> str:
        ticks = int(state.get("time_of_day", 0))
        if not state.get("thundering") and not 12542 <= ticks <= 23459:
            minutes = (ticks * 60) // 1000
            clock = f"{(6 + minutes // 60) % 24:02d}:{minutes % 60:02d}"
            return f"You can only sleep at night or during a thunderstorm. It is {clock} in the game now."
        x, y, z = block_coordinates(bed)
        position = state.get("position", {})
        dx = float(position.get("x", x + 0.5)) - (x + 0.5)
        dz = float(position.get("z", z + 0.5)) - (z + 0.5)
        if math.hypot(dx, dz) > 3.0 or abs(float(position.get("y", y)) - y) > 2.0:
            return "The bed is too far away. Walk right next to it and try again."
        monsters = sorted({found.name for found in self.scan_entities(radius=8) if found.is_monster})
        if monsters:
            return (f"You may not rest now, there are monsters nearby: {', '.join(monsters)}. "
                    "Defeat them or hide first.")
        return "Minecraft did not let you sleep. Is something on top of the bed, or is it someone else's bed?"

    # -- 9. fighting ----------------------------------------------------------------

    def attack_entity(self, entity: int | Mapping[str, Any], *, walk: bool = True, timeout: float = 10.0) -> dict[str, Any]:
        """Walk to a creature, aim at it and hit it once::

            zombie = mc.nearest_entity("zombie")
            if zombie:
                mc.attack_entity(zombie)

        After the hit it waits until your weapon is ready again (about 0.65
        seconds for a sword).

        Returns:
            ``{"hit": True, "gone": False}``. ``gone`` is True when the
            creature is not there any more, usually because it died.

        Raises:
            MinecraftRemoteTargetError: If the creature is gone, out of reach,
                or something is in the way.
        """

        entity_id, name = self._entity_id(entity)
        self._alive_state()
        found = self._find_entity(entity_id)
        if found is None:
            raise _target(f"The {name} is gone. It may have walked away or died.")
        if found.distance > 3.0 and walk:
            try:
                self.walk_to(found, stop_distance=2.0, timeout=timeout)
            except (_client.MinecraftRemoteNavigationError, _client.MinecraftRemoteTimeoutError) as error:
                raise _target(f"I could not get close to the {name}. {error}") from error
            found = self._find_entity(entity_id)
            if found is None:
                raise _target(f"The {name} is gone. It may have walked away or died.")
        if found.distance > 3.5:
            raise _target(f"The {name} is {found.distance:.1f} blocks away, too far to hit. Walk closer first.")
        if not self._aim_at_entity(found):
            raise _target(f"I could not aim at the {name}. Something is in the way.")
        self.attack()
        self.wait(_cooldown(self._held_item()))
        return {"hit": True, "gone": self._find_entity(entity_id) is None}

    def fight(
        self,
        entity: int | Mapping[str, Any],
        *,
        timeout: float = 30.0,
        min_health: float = 6.0,
    ) -> dict[str, Any]:
        """Fight a creature until it is gone, holding your best sword or axe::

            result = mc.fight(mc.nearest_entity("zombie"))
            if result["won"]:
                mc.chat("Got it in", result["swings"], "swings")

        The fight stops early when your health drops to ``min_health`` (6 is
        three hearts), so you can run or eat.

        Returns:
            ``{"won": True, "swings": 4, "health": 15.0, "reason": "..."}``.
        """

        entity_id, name = self._entity_id(entity)
        self._alive_state()
        for weapon in ("*_sword", "*_axe"):
            try:
                self.hold(weapon)
                break
            except _client.MinecraftRemoteTargetError:
                continue
        cooldown = _cooldown(self._held_item())
        swings = 0
        deadline = time.monotonic() + timeout

        def result(won: bool, health: float, reason: str) -> dict[str, Any]:
            return {"won": won, "swings": swings, "health": health, "reason": reason}

        while True:
            state = self.state()
            self._raise_if_paused(state)
            health = float(state.get("health", 0.0))
            if state.get("alive") is False:
                return result(False, 0.0, "You died. Call mc.respawn() to go on.")
            found = self._find_entity(entity_id)
            if found is None:
                return result(True, health, f"The {name} is gone.")
            if health <= min_health:
                return result(False, health, "Your health got low, so I stopped. Eat something and rest.")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return result(False, health, "Time is up.")
            if found.distance > 3.0:
                try:
                    self.walk_to(found, stop_distance=2.0, timeout=max(1.0, min(6.0, remaining)))
                except (_client.MinecraftRemoteNavigationError, _client.MinecraftRemoteTimeoutError,
                        _client.MinecraftRemoteTargetError):
                    self.wait(0.2)
                continue
            if not self._aim_at_entity(found):
                self.wait(0.2)
                continue
            try:
                self.attack()
            except _client.MinecraftRemotePauseError:
                raise
            except _client.MinecraftRemoteCommandError:
                continue  # It moved away from the crosshair just now.
            swings += 1
            self.wait(cooldown)

    # -- 10. villagers --------------------------------------------------------------

    @staticmethod
    def _offers(container: Mapping[str, Any]) -> list[Trade]:
        trades = []
        for offer in container.get("offers", []):
            cost, cost_2, result = (offer.get(key) or {"empty": True} for key in ("cost", "cost_2", "result"))
            trades.append(Trade({
                "index": int(offer.get("index", len(trades))),
                "cost": None if cost.get("empty") else short_name(str(cost["item"])),
                "cost_count": int(cost.get("count", 0)),
                "cost_2": None if cost_2.get("empty") else short_name(str(cost_2["item"])),
                "cost_2_count": 0 if cost_2.get("empty") else int(cost_2.get("count", 0)),
                "result": None if result.get("empty") else short_name(str(result["item"])),
                "result_count": int(result.get("count", 0)),
                "out_of_stock": bool(offer.get("out_of_stock", False)),
            }))
        return trades

    def open_trades(self, villager: int | Mapping[str, Any] | None = None, *, timeout: float = 3.0) -> list[Trade]:
        """Open the trading screen of the nearest villager and list its trades::

            for trade in mc.open_trades():
                print(trade)        # Trade(0: 24 paper -> 1 emerald)
            mc.close_screen()

        Args:
            villager: A villager or wandering trader from a search. Leave it
                out for the nearest one within 8 blocks.

        Raises:
            MinecraftRemoteTargetError: If there is no villager or it does
                not want to trade.
        """

        self._alive_state()
        container = self.container()
        if container.get("kind") == "merchant":
            return self._offers(container)
        if villager is None:
            villager = self.nearest_entity(["villager", "wandering_trader"], radius=8)
            if villager is None:
                raise _target("There is no villager within 8 blocks. Walk to a village first.")
        entity_id, name = self._entity_id(villager)
        found = self._find_entity(entity_id)
        if found is None:
            raise _target(f"The {name} is gone.")
        if found.distance > 3.0:
            self.walk_to(found, stop_distance=2.0)
        before = container.get("container_id")
        self.interact_entity(entity_id)
        deadline = time.monotonic() + timeout
        while True:
            container = self.container()
            if container.get("container_id") != before and _menu_kind(container) == "merchant":
                return self._offers(container)
            if time.monotonic() >= deadline:
                raise _target(
                    f"The {name} did not show its trades. Villagers without a job and baby villagers do not "
                    "trade. Stand right next to it, with nothing in your hand, and try again."
                )
            self._raise_if_paused(self.state())
            time.sleep(0.05)

    def trade(self, which: int | str, times: int = 1) -> int:
        """Buy from the villager whose trading screen is open::

            mc.open_trades()
            mc.trade("emerald")        # the trade that gives emeralds
            mc.trade(2, times=3)       # trade number 2, three times
            mc.close_screen()

        When no trading screen is open, the nearest villager is opened first
        and closed again at the end.

        Returns:
            How many items you received.

        Raises:
            MinecraftRemoteTargetError: If the villager has no such trade, it
                is sold out, or you cannot pay.
        """

        if isinstance(times, bool) or not isinstance(times, int) or times < 1:
            raise ValueError("times must be a whole number, 1 or more")
        self._alive_state()
        opened = self.container().get("kind") != "merchant"
        if opened:
            self.open_trades()
        container = self.container()
        container_id = container.get("container_id")
        offers = self._offers(container)

        def finish() -> None:
            self._take_out(container_id, 0, 1)
            if opened:
                self.close_screen()

        received = 0
        try:
            offer = self._choose_trade(offers, which)
            result_id = full_id(str(offer.result))
            before = self.count(result_id)
            for number in range(times):
                container = self._same_menu(container_id, "trading")
                offer = self._offers(container)[offer.index]
                if offer.out_of_stock:
                    if number == 0:
                        raise _target(f"This villager is sold out of {offer.result} for now. Come back later.")
                    break
                problem = self._cannot_pay(container, offer)
                if problem:
                    if number == 0:
                        raise _target(problem)
                    break
                container = self.call("select_trade", index=offer.index)
                ready_by = time.monotonic() + 2.0
                while _count_at(container, 2, result_id) <= 0:
                    if time.monotonic() >= ready_by:
                        raise _target("The villager did not hand over the trade. Try again.")
                    time.sleep(0.05)
                    container = self._same_menu(container_id, "trading")
                room = self._room_for(container, result_id, _count_at(container, 2, result_id))
                if room is None:
                    raise _target("Your inventory is full. Make some space and try again.")
                self.click_slot(2)       # Take the result onto the mouse cursor...
                self.click_slot(room)    # ...and put it into the inventory.
            received = self.count(result_id) - before
        except BaseException as error:
            _cleanup(error, finish)
            raise
        finish()
        return received

    @staticmethod
    def _choose_trade(offers: list[Trade], which: int | str) -> Trade:
        if not offers:
            raise _target("No trades are shown. Call mc.open_trades() next to a villager first.")
        if isinstance(which, int) and not isinstance(which, bool):
            if 0 <= which < len(offers):
                return offers[which]
            raise _target(f"This villager has trades 0 to {len(offers) - 1}, not {which}.")
        matches = name_matcher(str(which))
        found = [offer for offer in offers if offer.result and matches(full_id(offer.result))]
        if found:
            return next((offer for offer in found if not offer.out_of_stock), found[0])
        sells = ", ".join(sorted({str(offer.result) for offer in offers if offer.result}))
        raise _target(f'This villager does not sell "{which}". It sells: {sells}.')

    def _cannot_pay(self, container: Mapping[str, Any], offer: Trade) -> str | None:
        owned = self._owned()
        for cost, need in ((offer.cost, offer.cost_count), (offer.cost_2, offer.cost_2_count)):
            if not cost or need <= 0:
                continue
            cost_id = full_id(cost)
            have = owned.get(cost_id, 0) + _count_at(container, 0, cost_id) + _count_at(container, 1, cost_id)
            if have < need:
                return f"To buy {offer.result} you need {need} {cost}. You have {have}."
        return None

    @staticmethod
    def _room_for(container: Mapping[str, Any], item_id: str, amount: int) -> int | None:
        slots = _player_slots(container)
        for slot in slots:
            if slot.get("item") == item_id and int(slot.get("count", 0)) + amount <= int(slot.get("max_count", 64)):
                return int(slot["slot"])
        return next((int(slot["slot"]) for slot in slots if slot.get("empty")), None)

    # -- 11. enchanting --------------------------------------------------------------

    def enchant(self, option: int = 1, item: str | None = None, *, timeout: float = 3.0) -> dict[str, Any]:
        """Enchant an item at the nearest enchanting table::

            mc.enchant()                        # the item in your hand, option 1
            mc.enchant(3, "diamond_pickaxe")

        Option 1 is the cheapest (1 lapis lazuli, 1 level), option 3 the
        strongest (3 lapis, 3 levels). Bookshelves around the table make the
        options better.

        Returns:
            ``{"item": "diamond_pickaxe", "option": 3, "level": 27}``: the
            item and your experience level afterwards.

        Raises:
            MinecraftRemoteTargetError: If lapis, levels, the table or the
                item are missing, or the item cannot be enchanted.
        """

        if option not in (1, 2, 3) or isinstance(option, bool):
            raise ValueError("option must be 1, 2 or 3")
        state = self._alive_state()
        creative = self._creative(state)
        owned = self._owned()
        if item is None:
            item_id = self._held_item()
            if item_id is None:
                raise _target('Hold the item you want to enchant, or name it: mc.enchant(1, "diamond_sword").')
        else:
            item_id = self._pick_owned(item, owned)
            if item_id is None:
                raise _target(f"You have no {item} in your inventory." + similar_items_hint(item, owned if isinstance(owned, Mapping) else self._owned()))
        name = short_name(item_id)
        level = int(state.get("experience_level", 0))
        lapis = owned.get("minecraft:lapis_lazuli", 0)
        if not creative and lapis < option:
            raise _target(f"Enchanting option {option} needs {option} lapis lazuli. You have {lapis}.")
        if not creative and level < option:
            raise _target(f"Enchanting option {option} needs at least {option} experience levels. You have {level}.")

        container = self.container()
        opened = container.get("kind") != "enchantment"
        if opened:
            table = self.nearest_block("enchanting_table", radius=4)
            if table is None:
                raise _target("There is no enchanting table within 4 blocks. Walk to one first.")
            container = self._open_block_menu(table, ("enchantment",), "enchanting table", timeout)
        container_id = container.get("container_id")

        def finish() -> None:
            self._take_out(container_id, 0, 1)
            if opened:
                self.close_screen()

        try:
            self._take_out(container_id, 0, 1)
            container, moved = self._move_into(self._same_menu(container_id, "enchanting"), item_id, 1, 0)
            if moved < 1:
                raise _target(f"The enchanting table did not take the {name}.")
            if not creative:
                container, moved = self._move_into(container, "minecraft:lapis_lazuli", option, 1)
            costs = self._enchant_costs(container_id, timeout)
            if costs is not None:
                if not any(costs):
                    raise _target(
                        f"The enchanting table offers nothing for {name}. Only tools, weapons, armor, books and "
                        "a few other things can be enchanted, and only once."
                    )
                cost = costs[option - 1]
                if cost <= 0:
                    raise _target(f"There is no option {option} for {name}. Try a lower option.")
                if not creative and level < cost:
                    raise _target(
                        f"Option {option} needs level {cost}. You have level {level}. "
                        "Get more experience, or choose a lower option."
                    )
            before = self._same_menu(container_id, "enchanting")
            self.call("menu_button", button=option - 1)
            deadline = time.monotonic() + timeout
            while True:
                after = self._same_menu(container_id, "enchanting")
                if creative or int(self.state().get("experience_level", level)) < level or (
                    _count_at(after, 1) < _count_at(before, 1)
                ):
                    break
                if time.monotonic() >= deadline:
                    raise _target(
                        f"Minecraft did not enchant the {name}. You need enough levels and lapis lazuli "
                        "for that option."
                    )
                time.sleep(0.1)
        except BaseException as error:
            _cleanup(error, finish)
            raise
        finish()
        return {"item": name, "option": option, "level": int(self.state().get("experience_level", 0))}

    def _enchant_costs(self, container_id: Any, timeout: float) -> list[int] | None:
        """Levels the three options need, or None with an older mod."""

        deadline = time.monotonic() + min(timeout, 1.5)
        while True:
            container = self._same_menu(container_id, "enchanting")
            if "enchant_costs" not in container:
                return None
            costs = [int(cost) for cost in container["enchant_costs"]]
            if any(costs) or time.monotonic() >= deadline:
                return costs
            time.sleep(0.1)

    # -- 12. using items on things --------------------------------------------------

    def use_on(
        self,
        target: Any,
        item: str | None = None,
        *,
        seconds: float = 0.15,
    ) -> dict[str, Any]:
        """Hold an item and right-click a block or a creature with it::

            mc.use_on(mc.position_ahead(2, up=-1), "water_bucket")   # pour water
            mc.use_on(mc.nearest_block("grass_block"), "bone_meal")
            mc.use_on(mc.nearest_entity("sheep"), "shears")
            mc.use_on(mc.nearest_entity("cow"), "wheat")             # feed a cow

        Also good for flint and steel, a hoe on dirt, or an empty bucket on
        water or lava.

        Args:
            target: A block, a position, or a creature from a search.
            item: What to hold first. Leave it out to use what is in your hand.

        Raises:
            MinecraftRemoteTargetError: If the target is out of reach or
                hidden behind something.
        """

        self._alive_state()
        if target is None:
            raise TypeError("use_on() got None instead of a block or creature. Check the search result first.")
        if item is not None:
            self.hold(item)
        if isinstance(target, Mapping) and "x" not in target and isinstance(target.get("position"), Mapping):
            entity_id, name = self._entity_id(target)
            found = self._find_entity(entity_id)
            if found is None:
                raise _target(f"The {name} is gone.")
            if found.distance > 3.5:
                raise _target(f"The {name} is {found.distance:.1f} blocks away, too far to reach. Walk closer first.")
            if not self._aim_at_entity(found):
                raise _target(f"I could not aim at the {name}. Something is in the way.")
        else:
            x, y, z = block_coordinates(target)
            state = self.state()
            position = state["position"]
            eye = (float(position["x"]), float(position["y"]) + 1.62, float(position["z"]))
            if math.dist(eye, (x + 0.5, y + 0.5, z + 0.5)) > 5.0:
                raise _target(f"The block at ({x}, {y}, {z}) is too far away to reach. Walk closer first.")
            self.look_at((x, y, z))
            aimed = self.looking_at
            hit = aimed.get("type") == "block" and (aimed.get("x"), aimed.get("y"), aimed.get("z")) == (x, y, z)
            there = None if hit else self.block_at(x, y, z)
            if there is not None and not there.is_air and short_name(there.id) not in ("water", "lava"):
                # A small plant (young wheat, a sapling) only fills the bottom
                # of its block, so aim low instead of at the middle.
                self.look_at(x + 0.5, y + 0.07, z + 0.5, center=False)
                aimed = self.looking_at
                hit = aimed.get("type") == "block" and (aimed.get("x"), aimed.get("y"), aimed.get("z")) == (x, y, z)
            # Water and lava cannot be "hit" by the crosshair, but a bucket
            # still scoops them when the player looks at them.
            liquid = there is not None and short_name(there.id) in ("water", "lava")
            if not hit and not liquid and there is not None and not there.is_air:
                raise _target(
                    f"I could not aim at the block at ({x}, {y}, {z}). Something is in front of it, "
                    "or it is too far away. Walk closer first."
                )
        self.press("use", seconds=seconds)
        return self.state()
