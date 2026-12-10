from minecraft_remote.easy import mc

SEARCH_RADIUS = 24


def count_by_name(animals):
    counts = {}
    for animal in animals:
        name = animal.name
        counts[name] = counts.get(name, 0) + 1
    return counts


mc.resume_game()
animals = mc.find_animals(radius=SEARCH_RADIUS)

if not animals:
    mc.chat("No animals around here")
else:
    counts = count_by_name(animals)
    for name, number in counts.items():
        mc.chat(name, number)

    nearest = animals[0]
    mc.chat("The closest one is a", nearest.display_name)
    mc.look_at(nearest)
