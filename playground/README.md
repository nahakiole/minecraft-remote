# Playground

Scratch scripts for trying Minecraft Remote from VS Code.

1. Open Minecraft with the Fabric profile and enter a single-player world.
2. Open a `.py` file here and press **F5** ("Run this Minecraft script").
3. Press **Escape** in the game to stop a running program.

Useful: **Terminal → Run Task…** has "Minecraft: check the connection (doctor)".
More scripts to copy from: `examples/beginner/` and `docs/tutorials/challenges.md`.

## Demos

| File | What it does |
| --- | --- |
| `hello.py` | Says hello, prints where you are, walks a short corner. |
| `big_build.py` | Creative building: a glass ball and a pyramid appear in front of you. |
| `castle.py` | Builds a castle that fits the hill you stand on: walls along the hilltop, towers, a gate with stairs, a keep with furniture. Set `PREVIEW = True` to only print the plan. |

`big_build.py` and `castle.py` need a world with cheats allowed (Game Menu,
Open to LAN, Allow Commands: ON). They change the world and there is no undo,
so use a practice world.
