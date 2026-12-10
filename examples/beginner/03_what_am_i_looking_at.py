from minecraft_remote.easy import mc

mc.resume_game()
target = mc.looking_at
kind = target["type"]

if kind == "block":
    name = target["name"]
    mc.chat("You are looking at:", name)
    print(name, "at", target["x"], target["y"], target["z"])
elif kind == "entity":
    mc.chat("You are looking at a creature:", target["name"])
else:
    mc.chat("You are looking at nothing nearby")
