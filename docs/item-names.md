---
hide:
  - toc
---

# Item names

An item is anything you can carry in your inventory: tools, food, and most
blocks. Every item has a name for Python, in small letters with `_` instead
of spaces: **Iron Pickaxe** is `"iron_pickaxe"`.

Search the list, then click a name to copy it with its quotes.

<div class="name-list" data-kind="items" data-src="../assets/names/names.json">
<noscript>This page needs JavaScript to show the list.</noscript>
</div>

## Where you use an item name

```python
from minecraft_remote.easy import mc

bread = mc.count("bread")
print("You carry", bread, "bread")

if mc.has("iron_pickaxe"):
    mc.chat("Ready to mine")
else:
    mc.chat("I need an iron pickaxe first")
```

A `*` means "any letters". `mc.count("*_pickaxe")` counts every kind of
pickaxe you carry.

Most blocks are items too, with the same name: `"oak_planks"` is both. See
[Block names](block-names.md) and [Mob names](mob-names.md).
