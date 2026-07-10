Minecraft Remote - easy install package
=======================================

This folder contains a ready-made Minecraft Remote mod. You do not need to
build it yourself.

Before you begin
----------------

Install Fabric Loader for the matching Minecraft version. Fabric is the tool
that loads the mod when Minecraft starts:

  https://fabricmc.net/use/installer/

Install the mod
---------------

Windows:
  1. Double-click install-windows.bat.
  2. A black setup window may appear and close quickly. That is normal.

macOS or Linux:
  1. Open a terminal.
  2. Type: sh ./install-unix.sh
  3. Wait for a message that starts with "Installed".

The setup file copies the .jar next to it into the normal Minecraft mods
folder. It replaces older minecraft-remote jars but leaves other mods alone.

Default mod folders
-------------------

Windows: %APPDATA%\.minecraft\mods
macOS:   ~/Library/Application Support/minecraft/mods
Linux:   ~/.minecraft/mods

What to do next
---------------

Start Minecraft with the Fabric profile and open a single-player world. Then
follow the beginner guide to install uv, set up Python, and run your first
program:

  https://nahakiole.github.io/minecraft-remote/getting-started/
