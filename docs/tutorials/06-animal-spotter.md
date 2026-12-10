# 6. Animal spotter

The program looks around you, counts how many of each kind of animal it can
find, and reports the totals in chat. Then it turns your camera toward the
closest one.

## What you will learn

**Functions** and **dictionaries for counting**. A function is a named set of
instructions you can use again and again. A dictionary stores pairs of labels
and values, which is perfect for keeping a count for each animal name.

## The program

```python
--8<-- "examples/beginner/06_animal_spotter.py"
```

## Run it

Stand somewhere with animals nearby, such as a field with cows or sheep.
Replace the code in `main.py` with the program above, save it, and run:

```sh
uv run main.py
```

If you saved it as its own file, run `uv run 06_animal_spotter.py` instead.
The chat should show lines such as `cow 3` and `sheep 2`, then your camera
should turn toward the closest animal.

## What the code does

1. `def count_by_name(animals):` makes your own **function** named
   `count_by_name`. `animals` is a **parameter**: the value you hand the
   function when you use it. The indented lines under `def` are the
   function's body. They do not run yet. Python only remembers them for later.
2. `counts = {}` makes an empty dictionary.
3. `for animal in animals:` goes through the animals one at a time.
4. `name = animal.name` reads the animal's short name, such as `"cow"`.
5. `counts.get(name, 0)` reads the current count for that name. If the name is
   not in the dictionary yet, it gives `0`. Adding 1 and storing it back
   counts one more.
6. `return counts` hands the finished dictionary back to whoever used the
   function.
7. Below the function, the commands start. `mc.find_animals(radius=SEARCH_RADIUS)`
   gets a list of the animals nearby, nearest first. Animals are creatures
   such as cows, sheep, chickens, and fish. Monsters, villagers, and items
   lying on the ground are left out.
8. `if not animals:` checks whether the list is empty.
9. `counts = count_by_name(animals)` **calls** your function: now its body
   runs. The dictionary it returns is stored in `counts`.
10. `for name, number in counts.items():` goes through every label and value
    in the dictionary, and chats one line for each.
11. `animals[0]` is the first item in the list. The list is sorted, so this is
    the closest one. `display_name` is its name as the game shows it, such as
    `"Cow"`.
12. `mc.look_at(nearest)` turns the camera toward it.

Write your own functions near the top, under the settings and above the
commands. A function has to be defined before the line that calls it.

## Try changing it

1. Change `SEARCH_RADIUS` to `8`, then to `48`. How do the totals change?
2. Only count cows. Hint: inside the function, put `if name == "cow":` above
   the counting line, and indent the counting line four more spaces.
3. Add a line that prints the whole dictionary with `print(counts)`.
4. Write a second function above the commands, such as `total(counts)`, that
   adds up all the numbers and returns the total. Chat the total at the end.
5. Use `mc.find_nearby_entities(radius=SEARCH_RADIUS)` instead of
   `find_animals`. What else shows up in the list now?

## If something goes wrong

1. **"No animals around here":** there are no animals within the radius. Walk
   to another place or raise `SEARCH_RADIUS`.
2. **The camera turns to the wrong place:** animals move. The program looks at
   where the closest one was when it searched.
3. **`NameError: name 'count_by_name' is not defined`:** the function is
   defined below the line that uses it. Move the `def` part up, above the
   commands.

## Next

[Lesson 7: Build a tower](07-build-a-tower.md)
