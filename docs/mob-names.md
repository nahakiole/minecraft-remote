---
hide:
  - toc
---

# Mob names

A mob is anything alive in Minecraft: animals, villagers and monsters. Every
mob has a name for Python, in small letters with `_` instead of spaces:
**Polar Bear** is `"polar_bear"`.

Search the list or pick a group, then click a name to copy it with its quotes.

<div class="name-list" data-kind="mobs" data-src="../assets/names/names.json">
<noscript>This page needs JavaScript to show the list.</noscript>
</div>

## Where you use a mob name

```python
from minecraft_remote.easy import mc

cow = mc.nearest_entity("cow")
if cow is None:
    mc.chat("No cow near me")
else:
    mc.chat("A cow,", cow.distance, "blocks away")
    mc.look_at(cow)

sheep = mc.find_nearby_entities("sheep")
print("I see", len(sheep), "sheep")
```

`mc.nearest_animal()` and `mc.find_animals()` need no name: they find any
animal, and never a monster.

The groups are a rough guide. Some animals fight back when you hit them, and
a few monsters leave you alone until you come close.

Looking for blocks or things to carry? See [Block names](block-names.md)
and [Item names](item-names.md).
