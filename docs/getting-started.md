# Getting started

You are going to make Minecraft listen to a small Python program. You only
need to install Fabric and `uv` yourself. The Minecraft Remote Python package
will download and install the matching mod for you.

![A program with four numbered commands, and a block world where the player walks 3 blocks, turns right, walks 2 blocks and says Hello](assets/images/getting-started/hello-code-world.svg)

!!! note "It is okay to ask for help"

    Ask a grown-up, teacher, or experienced friend for help if an install
    screen is confusing. Once the tools are installed, the programming part is
    much easier.

## The four pieces

| Piece | What it does |
| --- | --- |
| **Minecraft Java Edition** | The game you can see and play. |
| **Fabric + Minecraft Remote mod** | Adds a local doorway that Python can talk through. |
| **Minecraft Remote Python SDK** | Turns Python commands into messages Minecraft understands. |
| **uv** | Sets up Python and keeps this project's tools together. |

The connection stays on your own computer by default. Use it in a
single-player practice world where it is okay to experiment.

![Your program talks to the Minecraft Remote SDK, which sends messages through a local doorway to the mod in Minecraft. Below are the seven setup steps of this page](assets/images/getting-started/setup-journey.svg)

## 1. Install Fabric

Fabric is a **mod loader**. It teaches Minecraft how to open extra pieces of
code called mods. Minecraft Remote is one of those mods.

1. Open the [official Fabric Installer](https://fabricmc.net/use/installer/).
2. Follow the instructions for your computer.
3. Choose Minecraft **26.2**.
4. Keep **Create Profile** selected.
5. Finish the installation.

You should now have a profile named **Fabric** in the Minecraft Launcher. You
do not need to start it yet.

!!! info "Why is Fabric still a separate step?"

    Fabric creates a launcher profile and asks you which Minecraft installation
    to change. Keeping this visible lets you make that choice yourself. The
    Minecraft Remote mod can be installed automatically after Fabric is ready.

## 2. Install uv

`uv` manages Python projects. It can download Python when needed, make a
private environment for this project, and install the Python SDK without
changing other Python programs on your computer.

Open PowerShell or a terminal and run the command for your computer.

=== "Windows PowerShell"

    ```powershell
    winget install --id=astral-sh.uv -e
    ```

=== "macOS or Linux"

    ```sh
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```

These are official installation methods from the
[uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

Close the terminal, open a new one, and check that uv works:

```sh
uv --version
```

If you see a version number, uv is ready.

!!! info "Why open a new terminal?"

    The installer teaches new terminals where the `uv` command lives. A
    terminal that was already open may not know the new location yet.

## 3. Make a Python project

Run these three commands one at a time. Each box has a copy button in its
corner.

First, make a folder named `minecraft-python`:

```sh
uv init --bare minecraft-python
```

Then move the terminal into that folder:

```sh
cd minecraft-python
```

Last, install Minecraft Remote version `0.9.3`. This also records it as a
project dependency and prepares a private Python environment inside the
folder:

```sh
uv add "minecraft-remote @ https://github.com/nahakiole/minecraft-remote/archive/refs/tags/v0.9.3.zip"
```

`uv add` is the project-friendly version of `pip install`: it installs the
package and remembers the dependency so the project can be set up again later.

!!! info "Why is there a version in the URL?"

    A version keeps the Python SDK and mod together as a tested pair. GitHub's
    [latest release page](https://github.com/nahakiole/minecraft-remote/releases/latest)
    is useful for people, but it is a web page rather than a Python package
    address. If the SDK is published to PyPI later, this command can become the
    shorter `uv add minecraft-remote`.

## 4. Let Python install the mod

Make sure Minecraft is closed, then run:

```sh
uv run minecraft-remote install
```

The command does the fiddly work for you:

1. reads the installed Python SDK version;
2. finds the matching GitHub release;
3. chooses the Windows, macOS, or Linux ZIP;
4. downloads and checks the ZIP;
5. copies the mod jar into Minecraft's `mods` folder; and
6. removes older Minecraft Remote jars while leaving other mods alone.

At the end, you should see an `Installed` message and the location of the mod.

!!! info "Do I need to update a download link?"

    No. The install command asks GitHub's release API for the correct asset.
    By default it installs the release matching your Python SDK. Advanced
    users can request GitHub's newest release with
    `uv run minecraft-remote install --latest`, but matching versions are
    safer.

!!! tip "Using a different launcher?"

    Pass its Minecraft folder explicitly:

    ```sh
    uv run minecraft-remote install --minecraft-dir "/path/to/.minecraft"
    ```

    See the [installer reference](reference/installer.md) for every option.

## 5. Start your world

1. Open the Minecraft Launcher.
2. Choose the **Fabric** profile.
3. Start Minecraft.
4. Open a single-player world.
5. Leave the world open.

When the world opens, Minecraft should show a chat message like
`Minecraft Remote v0.9.3 loaded`. This version comes from the installed mod
JAR, so it is a quick way to confirm that Minecraft loaded the release you
expected. The same message is also written to the Minecraft log.

The game may warn you that it is modded. That is expected. Minecraft Remote is
now waiting for your Python program.

!!! tip "Use a practice world"

    Create a flat or creative test world for your first programs. Code can move
    your player, use items, and change blocks.

## 6. Check that everything is connected

Make sure your single-player world is still open. Then, in the terminal inside
the `minecraft-python` folder, run:

```sh
uv run minecraft-remote doctor
```

The **doctor** checks every piece, one after the other, and prints one line
for each. When everything is ready, it looks roughly like this:

```text
Checking your Minecraft Remote setup...
OK       Python SDK: version 0.9.3
OK       Minecraft folder: /Users/alex/Library/Application Support/minecraft
OK       Fabric: fabric-loader-0.19.3-26.2
OK       Minecraft Remote mod: minecraft-remote-0.9.3.jar
OK       Connection: Minecraft answered at ws://127.0.0.1:8765
OK       World: a world is open
OK       Game paused: yes, the pause menu is open
         Note: Programs that move the player should call mc.resume_game() first.

Everything looks good. Try: uv run main.py
```

Your folder names and version numbers can be different. What matters is that
every line starts with `OK`. That means Python found the mod and the mod
answered back: you have connected all four pieces.

If a line starts with `PROBLEM`, the line under it starts with `Try this:` and
says what to do. Fix the first problem, then run the doctor again. The
[Troubleshooting](troubleshooting.md) page explains more.

## 7. Make your first program

Ask Minecraft Remote to write a first program for you:

```sh
uv run minecraft-remote new
```

It answers:

```text
Created main.py.
Next: open a single-player world in Minecraft, then run: uv run main.py
Press Escape in Minecraft to stop the program.
```

Open the `minecraft-python` folder in a code editor and open `main.py`. It
contains this program:

```python
from minecraft_remote.easy import mc

mc.resume_game()
mc.chat("Hello from Python!")
print("You are at", mc.player_position)
mc.walk_forward(2)
mc.turn_right()
```

The first line brings in `mc`, your connection to Minecraft. The lines under
it are commands, one per line. This short style is called
[easy mode](glossary.md#easy-mode). Larger programs use a longer
[frame](glossary.md#frame), which you will meet later.

Stand somewhere flat and clear in your world, then run:

```sh
uv run main.py
```

The program asks Minecraft to:

1. close the pause menu;
2. put a hello message in chat;
3. print your player's position in the terminal;
4. walk forward about two blocks; and
5. turn a quarter turn to the right.

Try changing the chat message, save the file, and run it again. Each time you
run `uv run main.py`, Python follows your program from top to bottom.

!!! info "Already have a `main.py`?"

    `new` does not overwrite a file that already exists. Give it another name,
    such as `uv run minecraft-remote new hello.py`, and run that file with
    `uv run hello.py`.

![Press Esc, the game pauses and the Game Menu opens, and the mod lets go of every key so your player stops](assets/images/getting-started/safe-stop.svg)

!!! warning "Escape is your stop button"

    Press **Escape** to open Minecraft's pause menu whenever you want the
    program to stop controlling your player. The mod releases movement keys
    when the game is paused.

## If something does not work

1. **Ask the doctor first:** run `uv run minecraft-remote doctor` and follow
   the `Try this:` line under the first `PROBLEM`.
2. **`uv` is not recognized:** close the terminal, open a new one, and try
   `uv --version` again.
3. **No matching release exists:** make sure the version in `uv add` has been
   published on the [releases page](https://github.com/nahakiole/minecraft-remote/releases).
4. **The command cannot find Minecraft:** use `--minecraft-dir` for a custom
   launcher location.
5. **Python says "I could not find Minecraft":** start Minecraft with the
   Fabric profile and open a single-player world.
6. **Minecraft reports a mod error:** check that Fabric, Minecraft Remote, and
   Minecraft all target version **26.2**.

You can still download a ZIP from the releases page and use its `.bat` or `.sh`
installer as a manual fallback. The [Troubleshooting](troubleshooting.md) page
lists the messages you might see, what they mean, and what to try.

## What to learn next

- [Start the First adventures lessons](tutorials/index.md)
- [Take on the challenges](tutorials/challenges.md)
- [Keep the cheat sheet next to you](cheat-sheet.md)
- [Understand coordinates and directions](concepts/coordinates.md)
- [See nearby blocks and creatures](guides/observing-world.md)
- [Learn more ways to move and look](guides/movement-looking.md)
- [Try complete example programs](examples/index.md)
- [Learn friendly Python tricks](guides/python-tips.md)

Developers who want to change the mod itself can follow the source-build steps
in [Contributing](contributing.md). Beginners do not need those steps.
