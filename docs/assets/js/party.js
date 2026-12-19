/* The party for a solved exercise on the Practice page: a banner, flying pieces and a
   sound. Every party is put together a little differently. The sounds are short files
   in assets/sounds; without them (or when a file cannot play) a fanfare is made with
   the Web Audio API. It all stays quiet when the speed quiz has its sound switched off. */
(function () {
  "use strict";
  var SOUNDS = 6;
  var here = document.currentScript && document.currentScript.src ? document.currentScript.src.replace(/js\/party\.js.*$/, "sounds/") : "";
  var lastSound = 0, lastWord = "", timer = null;
  var WORDS = ["SOLVED!", "YES!", "NICE!", "WOW!", "GREAT!", "BOOM!", "PERFECT!", "YOU DID IT!"];
  /* A small picture for every word, drawn in blocks like the game. Each letter is a colour,
     a dot is empty. The second value is how the picture moves. */
  var INK = {
    K: "#1b1b1b", W: "#ffffff",
    G: "#4caf50", g: "#2e7d32", L: "#b9f6ca",
    R: "#e53935", r: "#9a1b1b", P: "#ff8a80",
    Y: "#fdd835", y: "#f9a825", o: "#b8860b", l: "#fff59d",
    C: "#4dd0e1", D: "#00838f", c: "#b2ebf2", B: "#42a5f5",
  };
  var PICTURES = {
    "SOLVED!": [["............", ".........KK.", "........KGLK", ".......KGGgK", ".KK...KGGgK.", "KGLK.KGGgK..",
      "KGGGKGGgK...", ".KGGGGgK....", "..KGGgK.....", "...KgK......", "....K.......", "............"], "stamp"],
    "YES!": [["..KK....KK..", ".KRRK..KRRK.", "KRPPRKKRRRRK", "KRPWRRRRRRRK", "KRPRRRRRRRrK", "KRRRRRRRRRrK",
      ".KRRRRRRRrK.", "..KRRRRRrK..", "...KRRRrK...", "....KRrK....", ".....KK.....", "............"], "beat"],
    "NICE!": [[".....KK.....", "....KllK....", "....KlYK....", "KKKKlYYKKKKK", "KllYYYYYYYyK", ".KlYYYYYYyK.",
      "..KYYYYYyK..", "..KYYYYYyK..", ".KYYYyyYYyK.", ".KYYyKKyYyK.", "KYyKK..KKyyK", "KKK......KKK"], "turn"],
    "WOW!": [["............", ".KKKKKKKKKK.", "KooooooooooK", "KoyyyyyyyyoK", "KoyyyyyyyyoK", "KKKKKllKKKKK",
      "KooooWWooooK", "KoyyyllyyyoK", "KoyyyyyyyyoK", "KoyyyyyyyyoK", "KooooooooooK", ".KKKKKKKKKK."], "hop"],
    "GREAT!": [["............", ".K...KK...K.", "KlK.KllK.KlK", "KYK.KYYK.KYK", "KYYKYYYYKYYK", "KYYYYYYYYYyK",
      "KYRYYBBYYRyK", "KYRYYBBYYRyK", "KYYYYYYYYYyK", "KooooooooooK", ".KKKKKKKKKK.", "............"], "hop"],
    "BOOM!": [[".........l......", "........K.......", "KKKKKKKKKKKKKKKK", "KRRRPPRRRRRRRRrK", "KRRRRRRRRRRRRRrK", "KRRRRRRRRRRRRRrK",
      "KWWWWWWWWWWWWWWK", "KWKKKWKWWKWKKKWK", "KWWKWWKKWKWWKWWK", "KWWKWWKWKKWWKWWK", "KWWKWWKWWKWWKWWK", "KWWWWWWWWWWWWWWK",
      "KRRRRRRRRRRRRRrK", "KRRRRRRRRRRRRRrK", "KrrrrrrrrrrrrrrK", "KKKKKKKKKKKKKKKK"], "rattle"],
    "PERFECT!": [["....KKKK....", "...KccCCK...", "..KcWcCCCK..", ".KcWcCCCCDK.", "KcWcCCCCCDDK", "KccCCCCCCDDK",
      ".KCCCCCCDDK.", "..KCCCCDDK..", "...KCCDDK...", "....KCDK....", ".....KK.....", "............"], "shine"],
    "YOU DID IT!": [[".KKKKKKKKKK.", "KKlYYYYYYyKK", "K.KlYYYYyK.K", "K.KlYYYYyK.K", ".KKlYYYYyKK.", "...KlYYyK...",
      "....KYyK....", "....KYyK....", "...KKYyKK...", "..KooooooK..", "..KKKKKKKK..", "............"], "lift"],
  };
  function picture(word) {
    var data = PICTURES[word];
    if (!data) { return null; }
    var size = data[0].length;
    var svg = '<svg viewBox="0 0 ' + size + " " + size + '" shape-rendering="crispEdges" aria-hidden="true">';
    data[0].forEach(function (row, y) {
      row.split("").forEach(function (letter, x) {
        if (INK[letter]) { svg += '<rect x="' + x + '" y="' + y + '" width="1.02" height="1.02" fill="' + INK[letter] + '"/>'; }
      });
    });
    var holder = document.createElement("div");
    holder.className = "mr-picture mr-picture--" + data[1];
    // The picture sits in a glowing ring, with sparkles that twinkle around it.
    holder.innerHTML = '<span class="mr-glow"></span><span class="mr-art">' + svg + "</svg></span>" +
      [[-8, 6], [96, -4], [104, 62], [-14, 70], [46, -18]].map(function (spot, index) {
        return '<span class="mr-spark" style="left:' + spot[0] + "%;top:" + spot[1] + "%;animation-delay:" + (index * 0.23) + 's">✦</span>';
      }).join("");
    return holder;
  }
  var PALETTES = [
    ["#f2c230", "#66bb6a", "#42a5f5", "#ef5350", "#ab47bc", "#ffffff"],
    ["#f2c230", "#ffe082", "#ffb300", "#ffffff"],
    ["#66bb6a", "#17c964", "#b9f6ca", "#f2c230"],
    ["#42a5f5", "#80deea", "#ab47bc", "#f48fb1"],
    ["#ef5350", "#ff9800", "#f2c230", "#ffffff"],
  ];
  var BANNERS = ["#2e7d32", "#1565c0", "#6a1b9a", "#c62828", "#ef6c00"];

  function pick(list) { return list[Math.floor(Math.random() * list.length)]; }
  function between(low, high) { return low + Math.random() * (high - low); }
  function muted() {
    try { return Boolean(JSON.parse(window.localStorage.getItem("minecraft-remote-python-quiz") || "{}").muted); } catch (error) { return false; }
  }

  function sound() {
    if (muted()) { return; }
    var fallback = function () { if (typeof window.MinecraftRemoteWin === "function") { window.MinecraftRemoteWin(); } };
    if (!here || typeof window.Audio !== "function") { fallback(); return; }
    var number = lastSound;
    while (number === lastSound) { number = 1 + Math.floor(Math.random() * SOUNDS); }
    lastSound = number;
    try {
      var audio = new window.Audio(here + "win-" + number + ".mp3");
      audio.volume = 0.7;
      var played = audio.play();
      if (played && played.catch) { played.catch(fallback); }
    } catch (error) { fallback(); }
  }

  /* One flying piece. It starts at (x, y) in percent of the window and flies by (dx, dy). */
  function piece(party, colours, shape, x, y, dx, dy, delay, time) {
    var bit = document.createElement("span");
    bit.className = "mr-piece mr-piece--" + shape;
    if (shape === "star") { bit.textContent = pick(["★", "✦", "◆"]); bit.style.color = pick(colours); }
    else { bit.style.background = pick(colours); }
    bit.style.left = x + "%"; bit.style.top = y + "%";
    bit.style.setProperty("--mr-dx", dx + "vw"); bit.style.setProperty("--mr-dy", dy + "vh");
    bit.style.setProperty("--mr-spin", Math.round(between(-900, 900)) + "deg");
    bit.style.animationDelay = delay + "s"; bit.style.animationDuration = time + "s";
    party.appendChild(bit);
  }

  var PATTERNS = {
    rain: function (party, colours, shape) {
      for (var n = 0; n < 70; n += 1) { piece(party, colours, shape, between(0, 100), -4, between(-8, 8), between(90, 115), between(0, 0.6), between(1.4, 2.6)); }
    },
    burst: function (party, colours, shape) {
      for (var n = 0; n < 70; n += 1) {
        var angle = between(0, Math.PI * 2), far = between(15, 60);
        piece(party, colours, shape, 50, 42, Math.cos(angle) * far, Math.sin(angle) * far, between(0, 0.15), between(1.1, 2));
      }
    },
    cannons: function (party, colours, shape) {
      for (var n = 0; n < 80; n += 1) {
        var left = n % 2 === 0;
        piece(party, colours, shape, left ? 2 : 98, 96, (left ? 1 : -1) * between(10, 60), -between(35, 95), between(0, 0.4), between(1.2, 2.2));
      }
    },
    fountain: function (party, colours, shape) {
      for (var n = 0; n < 70; n += 1) { piece(party, colours, shape, between(44, 56), 100, between(-35, 35), -between(50, 105), between(0, 0.8), between(1.3, 2.3)); }
    },
  };

  window.MinecraftRemoteParty = function (title) {
    sound();
    var old = document.querySelector(".mr-party");
    if (old) { old.remove(); }
    window.clearTimeout(timer);
    var party = document.createElement("div");
    party.className = "mr-party";
    party.setAttribute("aria-hidden", "true");
    var colours = pick(PALETTES), shape = pick(["paper", "paper", "square", "dot", "star"]);
    PATTERNS[pick(Object.keys(PATTERNS))](party, colours, shape);
    var word = lastWord;
    while (word === lastWord) { word = pick(WORDS); }
    lastWord = word;
    var banner = document.createElement("div"), big = document.createElement("strong");
    banner.className = "mr-banner mr-banner--" + pick(["pop", "drop", "spin"]);
    banner.style.background = pick(BANNERS);
    big.textContent = word;
    var drawn = picture(word);
    if (drawn) { banner.appendChild(drawn); }
    banner.appendChild(big);
    if (title) { var small = document.createElement("span"); small.textContent = title; banner.appendChild(small); }
    party.appendChild(banner);
    document.body.appendChild(party);
    timer = window.setTimeout(function () { party.remove(); }, 3300);
  };
})();
