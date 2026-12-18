---
hide:
  - toc
---

# Block names

Every block in Minecraft has a name for Python. It is written in small
letters, with `_` instead of spaces: **Oak Planks** is `"oak_planks"`.

Search the list, then click a name to copy it with its quotes.

<div class="name-list" data-kind="blocks" data-src="../assets/names/names.json">
<noscript>This page needs JavaScript to show the list.</noscript>
</div>

## Where you use a block name

```python
from minecraft_remote.easy import mc

block = mc.nearest_block("oak_log")
print(block)

logs = mc.count("oak_log")
print("You carry", logs, "oak logs")

spot = mc.position_ahead(2)
mc.place_block(spot, block="oak_planks")
```

A `*` means "any letters". `mc.nearest_block("*_log")` finds any kind of log.

Not every block is also an item you can carry. Water, fire and air are
blocks, but you never have them in your inventory.

Looking for tools and food? See [Item names](item-names.md). Animals and
monsters are in [Mob names](mob-names.md).
