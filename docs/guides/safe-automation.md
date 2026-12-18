# Keep your programs safe

A program can break blocks, walk into lava, or keep running longer than you
meant it to. After reading this page, you know the few rules that keep your
worlds and your player safe, and how to stop a program that does something
you did not expect.

## Practice in a test world

Try new programs in a world you do not mind losing: a new flat world, or a
copy of your world. A program that breaks blocks cannot be undone.

Start small. Use a small search radius, a short distance, and only a few
repeats. Check that one step works before you put it inside a loop.

## Press Escape to stop

Press **Escape** in Minecraft to open the pause menu. The mod then lets go of
every key, and the next command that moves, looks, clicks, mines, or places
stops your program with a `MinecraftRemotePauseError`. In easy mode the
terminal shows `Stopped: the pause menu is open in Minecraft.` instead of a
long error.

Only Escape stops a program. If you click another window, such as the
terminal, Minecraft pauses itself, but the program keeps going: the next
command that moves your player brings Minecraft back to the front. See
[The game pauses when I click another window](../troubleshooting.md#the-game-pauses-when-i-click-another-window).

!!! warning "Do not undo the Escape key"

    `mc.resume_game()` closes the pause menu. Call it once at the start of
    your program, not inside a loop. Otherwise your program closes the menu
    again each time, and Escape cannot stop it.

## Wait with `mc.wait`, not `time.sleep`

Programs often wait between steps. Use `mc.wait(seconds)` for that:

```python
from minecraft_remote.easy import mc

mc.resume_game()
for minute in range(5):
    mc.chat("Still watching.")
    mc.wait(60)
```

Python's own `time.sleep(60)` waits too, but it does not talk to Minecraft
while it waits. Only commands that move, look, click, mine, or place notice
the pause menu. A program that only chats, reads, and sleeps never runs one,
so Escape cannot stop it, and you would have to press **Ctrl+C** in the
terminal.

`mc.wait` asks Minecraft a few times a second whether the pause menu is open.
As soon as it is, the program stops with the same
`Stopped: the pause menu is open in Minecraft.` message. When the wait is
over, `mc.wait` gives back a fresh `mc.state()`, so you can use its result
straight away. `mc.ask(...)`, which waits for the player to type an answer,
notices Escape in the same way.

## Give every loop a limit

`while True:` repeats forever. If something goes wrong, the program never
stops by itself. Use `for ... in range(...)` instead, so the loop has a
largest number of repeats:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        for step in range(10):
            log = mc.nearest_block("*_log", radius=8)
            if log is None:
                mc.chat("No more logs nearby.")
                break
            mc.walk_to(log)
            mc.mine_block(log)
        mc.chat("Done.")


if __name__ == "__main__":
    main()
```

This loop runs at most 10 times. `break` leaves it early when there is nothing
left to do.

## Check before you break or place

Commands that change the world act on whatever is there **right now**. Look
first, then act.

**Before you break a block**, check what is under the crosshair:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        target = mc.looking_at
        if target["type"] == "block" and target["id"] == "minecraft:oak_log":
            mc.mine_block()
        else:
            mc.chat("Not an oak log. Not mining.")


if __name__ == "__main__":
    main()
```

**After a search**, check for `None`. `nearest_block()` gives `None` when it
finds nothing, and using `None` as a block stops the program with an error:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        stone = mc.nearest_block("stone", radius=6)
        if stone is None:
            mc.chat("No stone nearby.")
        else:
            mc.chat("Stone found at", stone.x, stone.y, stone.z)


if __name__ == "__main__":
    main()
```

**Before you place a block**, check that you have one:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        spot = mc.position_ahead(2)
        if mc.has("oak_planks"):
            mc.place_block(spot, block="oak_planks")
        else:
            mc.chat("You have no oak planks.")


if __name__ == "__main__":
    main()
```

`place_block()` also checks for itself. It stops with a plain message if the
spot is taken, too far away, or would leave the block floating. To skip a
spot that is already full instead of stopping, ask `mc.block_at(spot).is_air`
first. `mc.build()` skips full spots by itself.

**Before you run a command**, read it twice. `mc.command(...)` works in
worlds with cheats on, and commands such as `fill` and `setblock` replace
blocks without asking and without an undo. Print `result["answer"]` to see
what Minecraft said: a wrong command gives an error message there instead of
doing anything.

**Before you walk through something you built**, switch off smart walking.
`mc.walk_to(...)` may break leaves, dig dirt and grass, and place dirt or
cobblestone from your inventory to get through. That is handy in the wild,
but not inside your own build, near a friend's house, or when you need your
blocks:

```python
from minecraft_remote.easy import mc

mc.resume_game()
spot = mc.position_ahead(5)
result = mc.walk_to(spot, break_leaves=False, dig_earth=False, place_blocks=False)
mc.chat("Placed", result["blocks_placed"], "and broke", result["blocks_broken"])
```

With all three switched off, both numbers stay at 0. The walker never breaks
stone, ores, wood, or other blocks that are not leaves or earth, even with
the switches on. See
[Smart walking](movement-looking.md#smart-walking-break-dig-and-build-on-the-way).

**Before you empty your pockets**, give a name. `mc.put_in_chest()` with no
name moves everything you carry into the chest, your tools too.
`mc.put_in_chest("cobblestone")` moves only the cobblestone.

## Watch your health

`mc.state()["health"]` is your health: `20` is full, and each heart is `2`.
In a long loop, check it and stop while you still have hearts left:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        for step in range(20):
            if mc.state()["health"] <= 10:
                mc.chat("Health is low. Stopping.")
                break
            mc.walk_forward(1)


if __name__ == "__main__":
    main()
```

## Who lets go of the keys

When a program holds a key, for example to walk, the key must be let go
again at the end. How that happens depends on how the program starts.

| Program starts with | When the program ends |
| --- | --- |
| `from minecraft_remote.easy import mc` (easy mode) | Easy mode lets go of every key and closes the connection for you, even after an error. |
| `with MinecraftRemote() as mc:` | When the `with` block ends, even after an error, the client lets go of every key and then closes the connection. |

Commands such as `walk_forward()`, `walk_to()`, and `mine_block()` let go of
their own keys when they finish. You only need to clean up yourself if you
hold a key with `mc.key(...)`. The next section shows how.

## Going deeper

This half explains the same ideas in more detail, with the tools larger
programs use. A good habit for every action is a small cycle: look, decide,
act, and check that it worked.

### Always let go of held keys

Keys pressed for a set time (timed keys, such as `mc.press("jump", 0.2)`) are
let go by the mod by itself. A key you hold with `mc.key("forward", True)`
stays down until you let go. Use `try`/`finally`, so the `finally` part runs
even when an error happens:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        mc.resume_game()
        try:
            mc.key("forward", True)
            # Observe the world while movement continues.
            print(mc.state()["position"])
        finally:
            mc.release_all()


if __name__ == "__main__":
    main()
```

Call `mc.release_all()` yourself in clean-up code, so movement stops before
your program's next decision. As a last safety net, the mod also lets go of
every key it controls when the connection (the WebSocket) closes. It notices
the closed connection a little later (it is asynchronous), so do not rely on
it instead of normal clean-up.

### Limit loops by time

A loop can also stop after a number of seconds. Use `time.monotonic()` for
this. It is a clock that only counts forward, so it does not jump when the
computer's clock changes:

```python
import time

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            state = mc.state()
            if state.get("pause_screen"):
                mc.release_all()
                break
            if state["looking_at"].get("id") == "minecraft:diamond_ore":
                mc.attack()
                break
            time.sleep(0.1)
        else:
            raise TimeoutError("Target was not found within five seconds")


if __name__ == "__main__":
    main()
```

The `else:` on a `while` loop runs only when the loop ends without `break`,
which here means the time ran out. This example checks `pause_screen` itself
because `time.sleep()` does not; `mc.wait(0.1)` in its place would stop the
program on Escape without that check. Avoid `while True` loops with no limit
around movement, mining, inventory clicks, or anything that talks over the
network.

### Read the game right before you act

`attack()`, `use()`, and `click_slot()` act on the game as it is at that
moment. Read the game's state immediately before you call them:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        target = mc.state()["looking_at"]
        if target.get("type") == "block" and target.get("id") == "minecraft:oak_log":
            mc.attack()


if __name__ == "__main__":
    main()
```

For inventory work, read `container()` again after a screen opens. Slot
numbers are different on each screen, and an old slot number can move the
wrong item. See [Inventory and crafting](inventory-crafting.md).

### Keep scans small

`scan_blocks()` checks every block in a cube around you. The mod limits the
radius to at most 16. To look for one kind of block, use
`mc.find_nearby_blocks()` instead: it reaches 256 blocks and only sends back
the matches. Use the smallest radius that works, then keep only the
blocks you want by their full ID (the namespaced ID, such as
`"minecraft:iron_ore"`):

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        ores = {
            "minecraft:iron_ore",
            "minecraft:deepslate_iron_ore",
        }
        nearby = [block for block in mc.scan_blocks(radius=6) if block["id"] in ores]
        nearby.sort(key=lambda block: block["distance"])
        print(nearby)


if __name__ == "__main__":
    main()
```

`mc.find_nearby_blocks(["iron_ore", "deepslate_iron_ore"], radius=6)` does the
same in one line and sorts nearest first. Smaller scans mean less work for
Minecraft (scans run on the same part of Minecraft that draws the game, the
client thread), and results that are easier to check.

### Catch only the errors you can handle

Every error from Minecraft Remote is a kind of `MinecraftRemoteError` (each
one inherits from it). So `except MinecraftRemoteError:` catches all of them,
and older programs that do that keep working. New programs should usually
catch a narrower kind:

| Error | What it means |
| --- | --- |
| `MinecraftRemoteTimeoutError` | Waiting for Minecraft or for a command such as `walk_forward()` took too long |
| `MinecraftRemotePauseError` | Escape opened the pause menu (the Game Menu) and stopped the controls |
| `MinecraftRemoteNavigationError` | No safe route was found, walking kept getting stuck, or something blocked `walk_forward()` |
| `MinecraftRemoteTargetError` | The block or item to act on is not usable: not under the crosshair, out of reach, missing from your inventory, a place where a block cannot go, or a craft that cannot be made |
| `MinecraftRemoteCommandError` | The mod refused a command for another reason |
| `MinecraftRemoteConnectionError` | The connection to Minecraft (the WebSocket) could not open, send, or receive |
| `MinecraftRemoteProtocolError` | The mod's answer was in the wrong format |

For example, handling a slow walk must not also swallow the Escape stop:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemoteTimeoutError


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            mc.walk_forward(5, timeout=4)
        except MinecraftRemoteTimeoutError:
            print("Walking was too slow; choose another plan")


if __name__ == "__main__":
    main()
```

`MinecraftRemotePauseError` is not a timeout, so this `except` does not catch
it, and it stops the program. If you want a friendly message when someone
presses Escape, catch it on its own and end the program:

```python
from minecraft_remote import MinecraftRemote, MinecraftRemotePauseError


def run_automation(mc: MinecraftRemote) -> None:
    mc.resume_game()
    mc.walk_forward(5, timeout=4)


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            run_automation(mc)
        except MinecraftRemotePauseError:
            print("Stopped because Escape opened the Game Menu")
            raise SystemExit(0)


if __name__ == "__main__":
    main()
```

`MinecraftRemoteTimeoutError` is also a kind of Python's own `TimeoutError`,
but the longer name makes clear where the error came from.

With several `except` parts, Python uses the first one that fits. Put the
narrow kinds before the general `MinecraftRemoteError`:

```python
from minecraft_remote import (
    MinecraftRemote,
    MinecraftRemoteError,
    MinecraftRemotePauseError,
    MinecraftRemoteTimeoutError,
)


def run_automation(mc: MinecraftRemote) -> None:
    mc.resume_game()
    mc.walk_forward(5, timeout=4)


def main() -> None:
    with MinecraftRemote() as mc:
        try:
            run_automation(mc)
        except MinecraftRemotePauseError:
            raise SystemExit("Stopped with Escape")
        except MinecraftRemoteTimeoutError as error:
            print(f"Timed out: {error}")
        except MinecraftRemoteError as error:
            print(f"Minecraft Remote failed: {error}")


if __name__ == "__main__":
    main()
```

`MinecraftRemotePauseError` is itself a kind of `MinecraftRemoteCommandError`.
Command errors keep two extra values from the mod: `code`, a short fixed word
a program can check, and `message`, the text for people. Use them for logging
or special handling.

### Ask before changing the world

A command-line program can do a "dry run" first: show what it would do, and
only act when you add `--yes`:

```python
import argparse

from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        parser = argparse.ArgumentParser()
        parser.add_argument("--yes", action="store_true", help="Actually modify the world")
        args = parser.parse_args()

        target = mc.state()["looking_at"]
        print("Target:", target)
        if not args.yes:
            raise SystemExit("Dry run only; pass --yes to continue")
        mc.attack()


if __name__ == "__main__":
    main()
```

The included attack and use command examples work this way, and so does
`examples/commands/mine_block.py` (see [Mine blocks](mining.md)).

### Say why the program stopped

Print the reason when your program stops. That makes problems much easier to
find than a loop that just ends:

```python
from minecraft_remote import MinecraftRemote


def stop_reason(state: dict) -> str | None:
    if state.get("pause_screen"):
        return "pause menu opened"
    if state["health"] <= 6:
        return f"low health ({state['health']})"
    if state["food"] <= 4:
        return f"low food ({state['food']})"
    return None


def main() -> None:
    with MinecraftRemote() as mc:
        reason = stop_reason(mc.state())
        print(reason or "Automation may continue")


if __name__ == "__main__":
    main()
```

`food` works like `health`: `20` is a full hunger bar.

### Safety checklist

Before you run a larger program, go through these questions:

- Is the world a test world, or do you have a backup?
- Does the program choose its target carefully, and print it before changing
  anything?
- Does every loop have a limit: a number of repeats or a `time.monotonic()`
  deadline?
- Does every movement have a timeout?
- Near your own builds or a friend's, do the walks use
  `break_leaves=False, dig_earth=False, place_blocks=False`, so a walk cannot
  dig into a floor or use up blocks you need?
- Are held keys let go in a `finally` part?
- Can Escape stop the program, or does the program close the pause menu again
  by itself?
- Does it wait with `mc.wait()` rather than `time.sleep()`, so Escape works
  while it waits?
- Does the program check health, dangers such as lava, and which screen is
  open, at the right moments?
- Does it read the inventory again after every screen change?
- Does it check that each block-breaking or item-moving step worked?
- Do errors stop the program, instead of being hidden and ignored?

## Next

- [Python tips](python-tips.md): loops, `None` checks, and other basics used
  on this page.
- [From easy mode to a real program](project-structure.md): the full form, and
  splitting programs into functions and files.
- [Troubleshooting](../troubleshooting.md): when something does not work.
