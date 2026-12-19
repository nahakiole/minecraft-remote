/* The explorer maps of "Walk to the gold block". Their maps are made new for every run,
   so a program cannot count squares: it has to look at the blocks around the player
   with mc.block_at( ). The programs are run by the playground's Python (playground.js).

   In a map: "." grass, "#" stone, "G" the gold block, "E" an emerald block in the
   floor, "L" lava in the floor. */
(function () {
  "use strict";

  var MOVES = [[0, -1], [1, 0], [0, 1], [-1, 0]];        // up, right, down, left on the picture
  var MAX_ACTIONS = 1500;
  var FLOORS = { ".": "grass_block", "G": "gold_block", "E": "emerald_block", "L": "lava", "~": "water" };

  /* Random numbers from a seed: the same seed always gives the same map. */
  function random(seed) {
    var state = seed >>> 0;
    return function () {
      state = (state + 0x6D2B79F5) >>> 0;
      var mixed = Math.imul(state ^ (state >>> 15), 1 | state);
      mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
      return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
    };
  }
  function between(rng, low, high) { return low + Math.floor(rng() * (high - low + 1)); }
  function shuffled(rng, list) {
    var copy = list.slice();
    for (var index = copy.length - 1; index > 0; index -= 1) {
      var other = Math.floor(rng() * (index + 1)), kept = copy[index];
      copy[index] = copy[other]; copy[other] = kept;
    }
    return copy;
  }
  function grid(width, height, fill) {
    var rows = [];
    for (var y = 0; y < height; y += 1) { rows.push(new Array(width + 1).join(fill).split("")); }
    return rows;
  }
  function board(rows, x, y, direction, more) {
    var result = { map: rows.map(function (row) { return row.join(""); }), start: { x: x, y: y, direction: direction } };
    Object.keys(more || {}).forEach(function (key) { result[key] = more[key]; });
    return result;
  }

  /* A hallway of unknown length. With emeralds: some floor squares are emerald blocks. */
  function hallway(rng, low, high, emeralds) {
    var steps = between(rng, low, high), rows = grid(3, steps + 3, "#"), count = 0;
    for (var y = 1; y <= steps + 1; y += 1) { rows[y][1] = "."; }
    rows[1][1] = "G";
    if (emeralds) {
      for (var at = 2; at <= steps; at += 1) { if (rng() < 0.45) { rows[at][1] = "E"; count += 1; } }
      if (!count) { rows[between(rng, 2, steps)][1] = "E"; count = 1; }
    }
    return board(rows, 1, steps + 1, 0, { count: count });
  }

  /* A wall with one gap, somewhere along it. The gold block lies behind the gap. */
  function gap(rng) {
    var width = between(rng, 6, 9), rows = grid(width + 2, 6, "#"), hole = between(rng, 1, width);
    for (var x = 1; x <= width; x += 1) { rows[4][x] = "."; rows[2][x] = "."; rows[1][x] = "."; }
    rows[3][hole] = "."; rows[1][hole] = "G";
    return board(rows, 1, 4, 1);
  }

  /* A winding path without side ways, cut into `wall`. Rooms lie on every second square. */
  function path(rng, wall) {
    for (;;) {
      var rows = grid(9, 9, wall), x = 1, y = 7, been = { "1,7": true }, rooms = 1, first = null;
      rows[y][x] = ".";
      for (;;) {
        var ways = shuffled(rng, [0, 1, 2, 3]).filter(function (way) {
          var nx = x + MOVES[way][0] * 2, ny = y + MOVES[way][1] * 2;
          return nx >= 1 && nx <= 7 && ny >= 1 && ny <= 7 && !been[nx + "," + ny];
        });
        if (!ways.length || rooms >= 11) { break; }
        var way = ways[0];
        if (first === null) { first = way; }
        rows[y + MOVES[way][1]][x + MOVES[way][0]] = ".";
        x += MOVES[way][0] * 2; y += MOVES[way][1] * 2;
        rows[y][x] = "."; been[x + "," + y] = true; rooms += 1;
      }
      if (rooms < 7) { continue; }                       // too short: make another one
      rows[y][x] = "G";
      return board(rows, 1, 7, between(rng, 0, 3));
    }
  }

  /* A maze where every room can be reached, and there is only one way between two rooms. */
  function maze(rng) {
    var rows = grid(9, 9, "#"), been = {}, far = { x: 1, y: 7, steps: 0 };
    (function dig(x, y, steps) {
      been[x + "," + y] = true; rows[y][x] = ".";
      if (steps > far.steps) { far = { x: x, y: y, steps: steps }; }
      shuffled(rng, [0, 1, 2, 3]).forEach(function (way) {
        var nx = x + MOVES[way][0] * 2, ny = y + MOVES[way][1] * 2;
        if (nx < 1 || nx > 7 || ny < 1 || ny > 7 || been[nx + "," + ny]) { return; }
        rows[y + MOVES[way][1]][x + MOVES[way][0]] = ".";
        dig(nx, ny, steps + 2);
      });
    })(1, 7, 0);
    rows[far.y][far.x] = "G";
    return board(rows, 1, 7, 0);
  }

  var AHEAD = "mc.block_at(mc.position_ahead(1)).is_air";
  var LEVELS = [
    {
      id: "explore-hallway", title: "How far?", idea: "while and looking ahead",
      text: "The hallway has a different length every time, so you cannot count the squares. Walk while the square ahead is free.",
      hint: AHEAD + " is True when the square ahead is free. Write while and that line with a colon, and under it mc.walk_forward(1). A big number like mc.walk_forward(20) runs into the wall.",
      solution: "while " + AHEAD + ":\n    mc.walk_forward(1)",
      make: function (rng) { return hallway(rng, 3, 9, false); },
    },
    {
      id: "explore-gap", title: "The gap in the wall", idea: "looking to the side, and not",
      text: "The wall on your left has one gap, in a different place every time. Walk along the wall until the gap is beside you. " +
        "The gold block lies 3 squares behind the gap.",
      hint: "mc.position_ahead(0, right=-1) is the square on your left. Walk while it is not free: while not mc.block_at(...).is_air: " +
        "Then turn left and walk 3. Your program must end on the gold block.",
      solution: "while not mc.block_at(mc.position_ahead(0, right=-1)).is_air:\n    mc.walk_forward(1)\nmc.turn_left()\nmc.walk_forward(3)",
      make: gap,
    },
    {
      id: "explore-path", title: "Follow the path", idea: "if, elif and else",
      text: "The path winds left and right, and it is new every time. If the square ahead is free, walk. If not, turn to the side that is free.",
      hint: "Use while True: and under it three cases. if the square ahead is free: walk 1. elif the square on your right, " +
        "mc.position_ahead(0, right=1), is free: turn right. else: turn left. The run stops by itself on the gold block.",
      solution: "while True:\n    if " + AHEAD + ":\n        mc.walk_forward(1)\n" +
        "    elif mc.block_at(mc.position_ahead(0, right=1)).is_air:\n        mc.turn_right()\n    else:\n        mc.turn_left()",
      make: function (rng) { return path(rng, "#"); },
      stop: true,
    },
    {
      id: "explore-maze", title: "The maze", idea: "the right-hand rule",
      text: "A new maze every time. Here is a trick that solves every maze of this kind: keep your right hand on the wall. " +
        "If the square on your right is free, turn right and walk. If not, walk ahead if you can. If not, turn left.",
      hint: "while True: and under it: if the square on your right, mc.position_ahead(0, right=1), is free: turn right and walk 1. " +
        "elif the square ahead is free: walk 1. else: turn left.",
      solution: "while True:\n    if mc.block_at(mc.position_ahead(0, right=1)).is_air:\n        mc.turn_right()\n        mc.walk_forward(1)\n" +
        "    elif " + AHEAD + ":\n        mc.walk_forward(1)\n    else:\n        mc.turn_left()",
      make: maze,
      stop: true,
    },
    {
      id: "explore-emeralds", title: "Count the emeralds", idea: "counting with a variable",
      text: "Some squares of the hallway are emerald blocks. Walk to the gold block and count the emerald blocks you step on. " +
        "At the end, tell the number with mc.chat( ).",
      hint: "Start with `count = 0`. After every step, look at the block under you: mc.block_at(mc.position_ahead(0, up=-1)).name " +
        "If it `== \"emerald_block\"`, add 1 to count. After the loop: mc.chat(count)",
      solution: "count = 0\nwhile " + AHEAD + ":\n    mc.walk_forward(1)\n" +
        "    if mc.block_at(mc.position_ahead(0, up=-1)).name == \"emerald_block\":\n        count = count + 1\nmc.chat(count)",
      make: function (rng) { return hallway(rng, 5, 10, true); },
      say: true,
    },
    {
      id: "explore-lava", title: "Across the lava", idea: "looking at the floor",
      text: "The path leads through lava, and nothing stands in your way: every square looks free. Look at the floor before you step. " +
        "Walk only when the floor ahead is not lava.",
      hint: "The floor ahead is mc.block_at(mc.position_ahead(1, up=-1)). Its `.name` is `\"lava\"` or not. Use the three cases of the path map: " +
        "ahead, then right with mc.position_ahead(0, up=-1, right=1), else turn left.",
      solution: "while True:\n    if mc.block_at(mc.position_ahead(1, up=-1)).name != \"lava\":\n        mc.walk_forward(1)\n" +
        "    elif mc.block_at(mc.position_ahead(0, up=-1, right=1)).name != \"lava\":\n        mc.turn_right()\n    else:\n        mc.turn_left()",
      make: function (rng) { return path(rng, "L"); },
      stop: true,
    },
  ];
  /* stop: the run ends by itself on the gold block, so the program may be a while True loop.
     On the other maps the program has to end on the gold block, not walk on into the wall. */
  LEVELS.forEach(function (level) { level.explore = true; level.runs = 3; });

  function tile(map, x, y) {
    var row = map[y];
    return row && x >= 0 && x < row.length ? row.charAt(x) : "";
  }

  /* The name of the block at a spot. up = 0 is where the player's feet are. */
  function blockName(map, x, y, up) {
    var kind = tile(map, x, y);
    if (kind === "" || kind === "#") { return up <= 1 ? "stone" : "air"; }
    if (up >= 0) { return "air"; }
    return up === -1 ? FLOORS[kind] : "stone";
  }

  /* Run a program on a map. `run` is the playground's run(text, host). The answer lists
     every step and turn, and how it ended:
     "gold", "bump", "lava", "end" (over, but not there), "chat" (there, wrong number), "problem". */
  function simulate(run, level, made, text) {
    var map = made.map, player = { x: made.start.x, y: made.start.y, direction: made.start.direction };
    var actions = [], outcome = null, tools = null;
    function stop(how) { outcome = how; throw { walkStop: true }; }
    function add(action, line) {
      if (actions.length >= MAX_ACTIONS) { throw new tools.Problem(line, "That is a very long walk. Is there a loop that never ends?"); }
      action.line = line; actions.push(action);
    }
    var host = {
      command: function (name, given, line) {
        tools = host.tools;
        var values, way;
        if (name === "walk_forward") {
          values = tools.take(given, ["blocks"], name, line);
          var far = "blocks" in values ? tools.whole(values.blocks, "mc.walk_forward", line) : 1;
          if (far < 0) { throw new tools.Problem(line, "mc.walk_forward needs 0 or more. To go back, turn around first."); }
          for (var walked = 0; walked < far; walked += 1) {
            var x = player.x + MOVES[player.direction][0], y = player.y + MOVES[player.direction][1], kind = tile(map, x, y);
            if (kind === "" || kind === "#" || kind === "~") {
              add({ bump: kind === "" ? "the edge of the map" : kind === "~" ? "the water" : "a stone block" }, line);
              stop("bump");
            }
            player.x = x; player.y = y;
            add({ step: true }, line);
            if (kind === "L") { stop("lava"); }
            if (kind === "G" && level.stop) { stop("gold"); }
          }
          return null;
        }
        if (name === "turn_left" || name === "turn_right" || name === "turn_around") {
          values = tools.take(given, name === "turn_around" ? [] : ["degrees"], name, line);
          var degrees = name === "turn_around" ? 180 : "degrees" in values ? tools.whole(values.degrees, "mc." + name, line) : 90;
          if (degrees % 90 !== 0) { throw new tools.Problem(line, "On this map you can only turn by 90 or 180 degrees."); }
          var turn = (name === "turn_left" ? -1 : 1) * degrees / 90;
          player.direction = ((player.direction + turn) % 4 + 4) % 4;
          add({ turn: turn }, line);
          return null;
        }
        if (name === "position_ahead") {
          values = tools.take(given, ["forward", "up", "right"], name, line);
          var ahead = "forward" in values ? tools.whole(values.forward, "mc.position_ahead", line) : 1;
          var up = "up" in values ? tools.whole(values.up, "up", line) : 0, right = "right" in values ? tools.whole(values.right, "right", line) : 0;
          way = MOVES[player.direction]; var side = MOVES[(player.direction + 1) % 4];
          return { spot: true, r: player.x + way[0] * ahead + side[0] * right, f: player.y + way[1] * ahead + side[1] * right, u: up };
        }
        if (name === "block_at") {
          values = tools.take(given, ["position"], name, line);
          if (!values.position || !values.position.spot) {
            throw new tools.Problem(line, "mc.block_at needs a spot, like this: mc.block_at(mc.position_ahead(1))");
          }
          var block = blockName(map, values.position.r, values.position.f, values.position.u);
          return { isBlock: true, name: block, id: "minecraft:" + block, is_air: block === "air" };
        }
        if (name === "chat") {
          var words = given.list.map(tools.show).join(" ");
          tools.say(words);
          add({ say: words }, line);
          return null;
        }
        throw new tools.Problem(line, "On this map I know mc.walk_forward, mc.turn_left, mc.turn_right, mc.turn_around, " +
          "mc.position_ahead, mc.block_at and mc.chat, not mc." + name + ".");
      },
    };
    var result = run(text, host), said = result.said || [];
    if (result.problem) { outcome = "problem"; }
    if (!outcome) {
      if (tile(map, player.x, player.y) !== "G") { outcome = "end"; }
      else if (level.say && said[said.length - 1] !== String(made.count)) { outcome = "chat"; }
      else { outcome = "gold"; }
    }
    return { actions: actions, outcome: outcome, problem: result.problem, said: said, player: player };
  }

  var api = {
    LEVELS: LEVELS,
    make: function (level, seed) { return level.make(random(seed)); },
    simulate: simulate,
    blockName: blockName,
  };
  if (typeof module !== "undefined" && module.exports) { module.exports = api; }
  if (typeof window !== "undefined") { window.WALK_EXPLORER = api; }
})();
