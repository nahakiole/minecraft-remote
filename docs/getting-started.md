# Getting started

You are going to make Minecraft listen to a tiny Python program. By the end,
your program will say hello and move your player two blocks.

![A young programmer uses a laptop to control a cheerful block world](assets/images/getting-started/hello-code-world.png)

!!! note "It is okay to ask for help"

    Installing Java, Fabric, and Python can be tricky the first time. Ask a
    grown-up, teacher, or experienced friend to help if a step feels confusing.

## What you need

Before you start, make sure you have:

- Minecraft Java Edition;
- a Fabric game profile for Minecraft **26.2** (the
  [Fabric Installer](https://fabricmc.net/use/installer/) can make one);
- [uv](https://docs.astral.sh/uv/) for running Python; and
- this project downloaded on your computer.

You only need to set up these tools once.

![Three stages of the setup journey: prepare the tools, install the mod, and connect to the game](assets/images/getting-started/setup-journey.png)

## 1. Open the project

Open a terminal in the `minecraft-remote` folder. A terminal is a window where
you type instructions for your computer.

Now prepare Python:

```sh
uv sync
```

When the command finishes without a red error, Python is ready.

## 2. Choose the right Java

The mod needs Java 25.

=== "macOS or Linux"

    This project includes an SDKMAN setup file. If you have
    [SDKMAN](https://sdkman.io/) installed, run:

    ```sh
    sdk env install
    sdk env
    ```

=== "Windows"

    Install JDK 25 and make sure `java -version` works in PowerShell. Ask a
    grown-up or teacher for help with this step if you need it.

Check that Java is ready:

```sh
java -version
```

Look for a version that starts with `25`.

## 3. Build and install the mod

Run one command. It builds the mod and puts it in Minecraft's `mods` folder.

=== "macOS or Linux"

    ```sh
    uv run python scripts/install_mod.py
    ```

=== "Windows"

    ```powershell
    uv run python scripts\install_mod.py
    ```

At the end, you should see a message starting with `Installed`.

!!! tip "Using a different Minecraft folder?"

    Some launchers keep Minecraft somewhere else. Add
    `--minecraft-dir "/path/to/.minecraft"` to the install command, or ask an
    experienced helper to find the right folder with you.

## 4. Start your world

1. Open the Minecraft Launcher.
2. Choose your **Fabric** profile.
3. Start Minecraft.
4. Open a single-player world.
5. Leave the world open while you use Python.

Use a test world where it is safe to experiment. The program can move your
player and change the world.

## 5. Say hello to Minecraft

Go back to the terminal and run:

```sh
uv run python examples/commands/ping.py
```

If everything is connected, Minecraft answers:

```text
{'ok': True}
```

That tiny answer means: **“Hello Python, I can hear you!”**

## 6. Look at your player

Ask Minecraft where your player is:

```sh
uv run python examples/commands/state.py
```

You will see information such as your position, health, and food level. The
numbers may look different in your world. That is normal.

## 7. Move two blocks

Stand somewhere flat and clear. Then run:

```sh
uv run python examples/commands/walk_forward.py 2
```

Your player should walk forward about two blocks.

![A hand uses the highlighted stop key while a shield protects the game world](assets/images/getting-started/safe-stop.png)

!!! warning "Your stop button"

    Press **Escape** to open Minecraft's pause menu whenever you want the
    program to stop controlling your player.

## Make your first program

Create a file named `hello_minecraft.py` in the project folder. Put this code
inside it:

```python
from minecraft_remote import MinecraftRemote


with MinecraftRemote() as minecraft:
    minecraft.resume_game()
    minecraft.chat("Hello from Python!")
    print(minecraft.state()["position"])
    minecraft.walk_forward(2)
```

Run your program:

```sh
uv run python hello_minecraft.py
```

Here is what each line asks Minecraft to do:

1. connect to the game;
2. close the pause menu;
3. put a hello message in chat;
4. print your player's position; and
5. walk forward two blocks.

You just wrote a Minecraft program. Nice work!

## If something does not work

Try these quick checks:

- Is Minecraft running with the **Fabric** profile?
- Is a single-player world open?
- Did the installer print `Installed`?
- Does `java -version` start with `25`?

The [troubleshooting page](troubleshooting.md) explains more errors and how to
fix them.

## Pick your next adventure

- [See nearby blocks and creatures](guides/observing-world.md)
- [Learn more ways to move and look](guides/movement-looking.md)
- [Try complete example programs](examples/index.md)
- [Learn friendly Python tricks](guides/python-tips.md)
