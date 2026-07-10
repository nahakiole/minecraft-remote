# Getting started

You are going to make Minecraft listen to a small Python program. You will not
build the mod yourself. Instead, you will download a ready-made ZIP, run its
setup file, and write a few lines of Python.

![A young programmer uses a laptop to control a cheerful block world](assets/images/getting-started/hello-code-world.png)

!!! note "It is okay to ask for help"

    Ask a grown-up, teacher, or experienced friend for help if an install
    screen is confusing. Once the tools are installed, the programming part is
    much easier.

## The four pieces

It helps to know what you are putting together:

| Piece | What it does |
| --- | --- |
| **Minecraft Java Edition** | The game you can see and play. |
| **Fabric + Minecraft Remote** | Adds a safe local doorway that Python can talk through. |
| **Python SDK** | Turns simple Python commands into messages Minecraft understands. |
| **uv** | Installs Python and keeps this project's Python tools together. |

The program only listens on your own computer by default. Use it in a
single-player test world where it is okay to experiment.

![Three stages of the setup journey: prepare the tools, install the mod, and connect to the game](assets/images/getting-started/setup-journey.png)

## 1. Install Fabric

Fabric is a **mod loader**. A mod loader teaches Minecraft how to open extra
pieces of code called mods. Minecraft Remote is one of those mods.

1. Open the [official Fabric Installer](https://fabricmc.net/use/installer/).
2. Follow the instructions for your computer.
3. Choose Minecraft **26.2**.
4. Keep **Create Profile** selected.
5. Finish the installation.

You should now have a profile named **Fabric** in the Minecraft Launcher. You
do not need to start it yet.

!!! info "Why do this first?"

    The Minecraft Remote file cannot load by itself. Fabric finds the file and
    starts it when Minecraft opens.

## 2. Download Minecraft Remote

Open the [Minecraft Remote releases page](https://github.com/nahakiole/minecraft-remote/releases/latest).

Find the **Assets** section and download the ZIP for your computer:

| Your computer | Look for a name ending in |
| --- | --- |
| Windows | `windows-latest.zip` |
| macOS | `macos-latest.zip` |
| Linux | `ubuntu-latest.zip` |

Do not choose GitHub's automatically generated **Source code** ZIP. Choose the
Minecraft Remote ZIP from the Assets list.

After the download finishes, open the ZIP and extract it. Usually you can
right-click the file and choose **Extract All**, **Uncompress**, or **Extract
Here**.

!!! info "What is inside the ZIP?"

    It contains the ready-made Minecraft Remote mod and two small setup files.
    The mod was already built and checked by GitHub Actions, so you do not need
    a developer JDK, SDKMAN, Gradle, or the source code.

## 3. Run the setup file

The setup file copies the mod into Minecraft's `mods` folder. It also removes
an older Minecraft Remote mod from that folder, but it leaves other mods alone.

=== "Windows"

    1. Open the extracted folder.
    2. Double-click **`install-windows.bat`**.
    3. A black setup window may appear and close quickly. That is normal.

=== "macOS or Linux"

    1. Open a terminal.
    2. Type `sh` followed by one space.
    3. Drag **`install-unix.sh`** from the extracted folder into the terminal.
    4. Press Enter.
    5. Wait for a message that starts with `Installed`.

!!! info "What did the setup file change?"

    It copied one `.jar` file into Minecraft's normal `mods` folder. A `.jar`
    is a package of Java code. You are using a prebuilt package, so you do not
    have to compile it yourself.

## 4. Check that the mod starts

1. Open the Minecraft Launcher.
2. Choose the **Fabric** profile.
3. Start Minecraft.
4. Open a single-player world.
5. Leave the world open.

The game may warn you that it is modded. That is expected. Minecraft Remote is
now waiting for a Python program on your computer.

!!! tip "Use a practice world"

    Create a flat or creative test world for your first programs. Code can move
    your player, use items, and change blocks.

## 5. Install uv

`uv` is a tool for Python projects. It can download Python when needed, create
a private environment for your project, and install the Minecraft Remote Python
SDK. This keeps the project away from your computer's other Python programs.

Open PowerShell or a terminal and run the command for your computer.

=== "Windows PowerShell"

    ```powershell
    winget install --id=astral-sh.uv -e
    ```

=== "macOS or Linux"

    ```sh
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```

These commands download the official installer from Astral, the team that
makes uv. You can read about other installation choices in the
[official uv installation guide](https://docs.astral.sh/uv/getting-started/installation/).

Close the terminal, open a new one, and check the installation:

```sh
uv --version
```

If you see a version number, uv is ready.

!!! info "Why close and reopen the terminal?"

    The installer teaches new terminals where the `uv` command lives. A
    terminal that was already open may not know the new location yet.

## 6. Make a Python project

Run these commands one at a time:

```sh
uv init --bare minecraft-python
cd minecraft-python
uv add "minecraft-remote @ https://github.com/nahakiole/minecraft-remote/archive/refs/tags/v0.3.zip"
```

Here is what happened:

1. `uv init` made a new folder named `minecraft-python`.
2. `cd` moved the terminal into that folder.
3. `uv add` installed the Minecraft Remote Python SDK from release `v0.3`.
4. uv also prepared a private Python environment inside the folder.

You can leave that environment alone. uv will use it whenever you run a command
that starts with `uv run`.

## 7. Say hello to Minecraft

Open the `minecraft-python` folder in a code editor. Create a file named
`main.py`, then put this code inside it:

```python
from minecraft_remote import MinecraftRemote


with MinecraftRemote() as minecraft:
    print(minecraft.ping())
```

Save the file. Make sure your single-player world is still open, then run:

```sh
uv run main.py
```

Minecraft should answer:

```text
{'ok': True}
```

That answer means the Python SDK found the mod and the mod answered back. You
have connected all four pieces.

## 8. Try your first commands

Replace the code in `main.py` with this:

```python
from minecraft_remote import MinecraftRemote


with MinecraftRemote() as minecraft:
    minecraft.resume_game()
    minecraft.chat("Hello from Python!")
    print(minecraft.state()["position"])
    minecraft.walk_forward(2)
```

Stand somewhere flat and clear, save the file, and run it again:

```sh
uv run main.py
```

The program asks Minecraft to:

1. close the pause menu;
2. put a hello message in chat;
3. print your player's position; and
4. walk forward about two blocks.

![A hand uses the highlighted stop key while a shield protects the game world](assets/images/getting-started/safe-stop.png)

!!! warning "Escape is your stop button"

    Press **Escape** to open Minecraft's pause menu whenever you want the
    program to stop controlling your player. The mod releases movement keys
    when the game is paused.

## If something does not work

Work down this list in order:

1. **`uv` is not recognized:** close the terminal, open a new one, and try
   `uv --version` again.
2. **The setup file cannot find Minecraft:** make sure you use the normal
   Minecraft Launcher folder. Other launchers may store mods somewhere else.
3. **Python says connection refused:** start Minecraft with the Fabric profile
   and open a single-player world.
4. **Minecraft closes or reports a mod error:** check that Fabric, Minecraft
   Remote, and Minecraft all target version **26.2**.
5. **Ping works but movement does not:** click the Minecraft window, stand in a
   clear place, and make sure a world is open.

See [Troubleshooting](troubleshooting.md) for more detailed checks.

## What to learn next

- [See nearby blocks and creatures](guides/observing-world.md)
- [Learn more ways to move and look](guides/movement-looking.md)
- [Try complete example programs](examples/index.md)
- [Learn friendly Python tricks](guides/python-tips.md)

Developers who want to change the mod itself can follow the source-build steps
in [Contributing](contributing.md). Beginners do not need those steps.
