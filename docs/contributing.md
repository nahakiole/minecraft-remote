# Contributing

Contributions should keep the Java protocol, Python SDK, examples, and documentation consistent.

## Set up the repository

Requirements are listed in [Getting started](getting-started.md). Then install the Python environment and documentation tools:

```sh
uv sync --extra docs
```

Build the Fabric mod with the wrapper:

```sh
sdk env
```

```sh
scripts/build.sh
```

On Windows:

```powershell
scripts\build.ps1
```

## Before changing an API method

Trace the complete surface:

1. Java dispatch and implementation in `RemoteCommandHandler`.
2. Raw request and response shape.
3. Python method signature and behavior in `client.py`.
4. Public docstring used by mkdocstrings.
5. Manual protocol and data-model documentation.
6. One focused command example.
7. Regression tests for Python-side behavior.

Avoid documenting behavior that the implementation does not guarantee, especially timing, visibility, pathfinding, and inventory slot stability.

## Run checks

```sh
PYTHONPATH=python python -m unittest discover -s tests -v
```

```sh
python -m compileall -q python examples scripts tests
```

```sh
uv run --extra docs mkdocs build --strict
```

```sh
uv build
```

```sh
./gradlew build
```

Use the required JDK from `gradle.properties`. GitHub Actions repeats Python, Java, package, and documentation checks.

## Add tests

The Python tests use the standard library's `unittest` and fake WebSocket/state methods. Prefer deterministic tests that do not require a running Minecraft client for request serialization, helper calculations, cleanup, and error conversion.

Live Minecraft behavior still needs a controlled single-player test world. Record:

- Minecraft and Fabric versions;
- starting screen and player state;
- command parameters;
- expected response or visible effect;
- cleanup and stop behavior.

## Documentation style

- Lead with a working example, then explain constraints.
- Use exact namespaced IDs such as `minecraft:oak_log`.
- State whether coordinates are block or world coordinates.
- Mark destructive commands and unsafe network configuration clearly.
- Distinguish guaranteed behavior from lightweight heuristics.
- Cross-link the generated API instead of copying every signature.
- Make every fenced Python example a complete script with `main()`, an import
  guard, and `MinecraftRemote() as mc`; keep reusable helpers at module level.

See [Documentation development](development.md) for preview and deployment commands.

## Version updates

`scripts/update_versions.py` updates Minecraft, Fabric Loader, Fabric Loom, Java metadata, and the README summary. Minecraft source compatibility may still require Java changes.

Before a release, keep these versions aligned:

- `gradle.properties` → `mod_version`
- `pyproject.toml` → `[project].version`
- the Git tag, such as `v0.9.3`

Run all checks against the exact release commit before creating the tag.
