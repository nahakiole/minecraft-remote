# Troubleshooting

Work from the connection layer toward the game action. Start with `ping`, then `state`, then the smallest command that reproduces the problem.

## Connection refused

Typical symptoms include `ConnectionRefusedError` or a `websocket` connection exception.

Check that:

1. Minecraft is running with the matching Fabric profile.
2. The Minecraft Remote mod jar is in that profile's `mods` directory.
3. The mod and Minecraft versions match `gradle.properties`.
4. `minecraft-remote.json` has `"enabled": true`.
5. The SDK URL uses the same host and port as the mod.
6. Another process is not already occupying the configured port.

Look in the Minecraft log for:

```text
Minecraft Remote WebSocket server listening on ws://127.0.0.1:8765
```

Then retry:

```sh
uv run python examples/commands/ping.py
```

## “Open a single-player world before using this command”

The WebSocket server can be alive at the title screen, so `ping()` succeeds there. Open a single-player world before calling `state()`, scans, inventory methods, or interactions.

## Check which mod version Minecraft loaded

Every time you enter a world from the title screen, the mod shows
`Minecraft Remote v... loaded` in chat and writes the same message to the
Minecraft log. The displayed value is read from the installed JAR metadata.
If it is not the version you expected, close Minecraft and replace the older
Minecraft Remote JAR in the `mods` folder.

## “Game is paused”

Opening the single-player pause menu is the automation stop signal. Input-related commands release managed keys and fail rather than closing it.

The Python client raises `MinecraftRemotePauseError` for this condition. Do
not hide it inside a timeout retry:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote() as mc:
        from minecraft_remote import MinecraftRemoteTimeoutError

        try:
            mc.walk_forward(5, timeout=4)
        except MinecraftRemoteTimeoutError:
            print("Movement timed out")


if __name__ == "__main__":
    main()
```

Because the catch is narrow, pressing Escape still exits through the separate
pause exception. See [Catch only the errors you can handle](guides/safe-automation.md#catch-only-the-errors-you-can-handle).

- If you are intentionally starting a run, call `mc.resume_game()` once.
- If the menu was opened to stop a run, leave it open, let the script exit, and inspect the error.
- Do not repeatedly call `resume_game()` inside an automation loop; that would defeat the stop signal.

## A movement helper timed out

`walk_forward()`, `walk_to_block()`, and `navigate_to_block()` can time out
because of entities, knockback, changing blocks, unsuitable terrain, or an
unreachable target. The navigator also stops when its conservative scan finds
no route that satisfies the cliff, water, and hazard rules.

Try:

- reducing the requested distance;
- increasing the timeout modestly;
- using `state()["position"]` before and after the action;
- increasing `scan_radius` up to 16 for a wider detour;
- checking whether `max_drop`, water, hazard, or cave preferences rule out the
  only available route;
- using `pathfinding=False` only after you have independently checked an open
  direct route;
- using a larger `stop_distance` for solid target blocks;
- avoiding sprint in tight terrain.

Do not solve every timeout by making it unbounded. A timeout protects the world and your program from unknown state.

## A movement call appears to block

Every SDK call is synchronous. The Python client sends one JSON request and
waits for the response with the same ID. The mod schedules that work on
Minecraft's client thread, so Python can appear stuck while Minecraft is
loading chunks, changing screens, lagging, or processing a large block scan.

Two timeout values are involved:

- `MinecraftRemote(timeout=10)` is the maximum wait for one socket operation;
- `walk_to_block(timeout=20)` is checked between socket operations and cannot
  interrupt a socket receive already in progress.

For diagnosis, use a shorter socket timeout and enable the JSON-lines trace:

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with MinecraftRemote(timeout=3.0, debug=True) as mc:
        mc.resume_game()
        mc.walk_to_block(10, 64, -3, timeout=15)


if __name__ == "__main__":
    main()
```

Debug output goes to stderr and includes every outgoing and incoming WebSocket
message, request duration, route plan, waypoint, recovery jump, stall, replan,
and cleanup.
You can also enable it without changing code:

=== "macOS or Linux"

    ```sh
    MINECRAFT_REMOTE_DEBUG=1 uv run python examples/commands/walk_to_block.py 10 64 -3
    ```

=== "Windows PowerShell"

    ```powershell
    $env:MINECRAFT_REMOTE_DEBUG = "1"
    uv run python examples\commands\walk_to_block.py 10 64 -3
    ```

The walking examples also accept `--debug`.

### Save a trace to a file

```python
from minecraft_remote import MinecraftRemote


def main() -> None:
    with open("minecraft-remote-debug.jsonl", "w", encoding="utf-8") as trace:
        with MinecraftRemote(debug=True, debug_stream=trace, timeout=3.0) as mc:
            mc.resume_game()
            mc.navigate_to_block(10, 64, -3)


if __name__ == "__main__":
    main()
```

Large messages are shortened after 10,000 characters by default. Pass
`debug_max_length=0` to retain complete scan responses.

### Read the last trace events

- `socket.send` with no later `socket.receive`: Minecraft did not answer before
  the socket timeout. Inspect the game window and Minecraft log.
- A slow `request.completed` for `scan_blocks`: reduce `scan_radius`; radius 12
  checks 15,625 positions and radius 16 checks 35,937 on Minecraft's client
  thread.
- Repeated `navigation.segment_stalled`: the route exists in the block model,
  but the player is not moving. Look for an entity, unusual collision shape,
  closed door, knockback, or a screen stealing input.
- `navigation.aligning` or `navigation.corner_alignment`: the player was facing
  too far away from the route to move safely. A normal sharp corner uses sneak
  speed while the camera turns; a near-reversal stops forward movement first.
- `navigation.segment_deviated`: momentum carried the player past a waypoint
  outside its safe corridor. The navigator releases input and replans from the
  current position instead of turning back toward a point behind the player.
- `navigation.segment_recovery`: progress toward the active waypoint stopped,
  so the navigator tried one bounded jump before deciding to rescan.
- `request.rejected` with `Game is paused`: Escape correctly stopped the run.
- `response.ignored`: a response with another request ID was received. Avoid
  sharing one connection with code that bypasses the client's call lock.

The trace may contain coordinates, inventory contents, or chat text returned by
your local game. Review it before sharing it publicly.

## The camera points at the wrong block

`look_at()` aims geometrically; another block may obstruct the target. Aim, then inspect `state()["looking_at"]`. If the coordinates differ, move to a clearer position or handle the obstruction.

For exact world-space points rather than block centers, pass `center=False`.

## Inventory clicks affect the wrong slot

The menu changed or the script reused stale slot indices.

1. Open the intended screen.
2. Call `state()` and confirm `screen`.
3. Call `container()` after the screen is open.
4. Print occupied slots and their indices.
5. Send one click.
6. Read `container()` again before continuing.

Remember that `inventory()` logical slots and `container()` menu slots serve different purposes.

## A crafting output never appears

Check that:

- the correct 2×2 or 3×3 screen is open;
- recipe slots contain the required item IDs and counts;
- the cursor is not holding an unexpected stack;
- the grid was empty before placement;
- you allowed a short polling interval for the output to update.

Run `examples/craft_planks.py --list` and test a simple recipe such as `planks` first.

## “Unknown key” or “Unknown click_type”

Use the canonical values from the [WebSocket protocol reference](reference/websocket.md#key-names) and [inventory guide](guides/inventory-crafting.md#click-a-slot). Python passes these strings to the mod; misspellings are reported as `command_failed` errors.

## Import fails or imports the wrong file

Do not name your script `minecraft_remote.py` or create a folder with that name beside it. Python may import your file instead of the installed package.

Confirm the active environment:

```sh
uv run python -c "import minecraft_remote; print(minecraft_remote.__file__)"
```

Reinstall the checkout if necessary:

```sh
uv sync
```

## Java build reports the wrong JDK

The required toolchain is `java_version` in `gradle.properties`. Install that JDK and point `JAVA_HOME` at it:

```sh
JAVA_HOME=/path/to/required-jdk scripts/build.sh
```

Confirm what the shell sees with `java -version` and `$JAVA_HOME/bin/java -version`.

## Documentation does not deploy

In GitHub repository settings, choose **Pages → Build and deployment → Source → GitHub Actions**. Then inspect the `Documentation` workflow.

Locally reproduce the same strict build:

```sh
uv sync --extra docs
uv run --extra docs mkdocs build --strict
```

A successful workflow on `main` deploys the `site` artifact. Pull requests build the site but do not deploy it.

## Problems after a Minecraft update

Minecraft internal APIs and screen class names can change between releases. Run `scripts/update_versions.py`, rebuild, and then verify:

1. the Java project compiles;
2. `ping()` and `state()` work;
3. scan response fields are present;
4. key input releases correctly;
5. inventory and crafting menu indices still match the examples.

Version metadata can update automatically; compatibility of Minecraft internals still requires code review and testing.
