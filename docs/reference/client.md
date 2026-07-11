# Python API reference

This page is generated from the public type signatures and docstrings in `python/minecraft_remote/client.py`. Updating the implementation updates this reference the next time MkDocs builds.

Use the task guides for behavior and examples:

- [Observe the world](../guides/observing-world.md): state, blocks, entities, and selection patterns
- [Movement and looking](../guides/movement-looking.md): blocking semantics, keys, angles, and verification
- [Inventory and crafting](../guides/inventory-crafting.md): slots, click types, and recipes
- [WebSocket protocol](websocket.md): raw command parameters and response envelopes

All methods are synchronous Python methods. Parameters named `async_` are a non-blocking alias and do not return an awaitable.

::: minecraft_remote.client
    options:
      members:
        - MinecraftRemoteError
        - MinecraftRemoteConnectionError
        - MinecraftRemoteTimeoutError
        - MinecraftRemoteProtocolError
        - MinecraftRemoteCommandError
        - MinecraftRemotePauseError
        - MinecraftRemoteNavigationError
        - MinecraftRemoteTargetError
        - PlayerPosition
        - MinecraftRemote
      show_source: true
      show_root_heading: false
      show_root_toc_entry: false
      show_symbol_type_heading: true
      show_symbol_type_toc: true
