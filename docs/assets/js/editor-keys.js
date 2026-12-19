/* Shared by the code editors of the Practice page. Every change goes through the
   browser's own editing command, so Ctrl + Z and Ctrl + Y keep working. Setting
   textarea.value directly would throw the undo history away. */
(function () {
  "use strict";

  /* Replace the text from start to end. The cursor lands behind the new text. */
  function put(area, start, end, text) {
    area.focus({ preventScroll: true });
    area.setSelectionRange(start, end);
    var done = false;
    try { done = document.execCommand(text ? "insertText" : "delete", false, text); } catch (error) { done = false; }
    if (!done) {                                   // an old browser: change it by hand, without undo
      area.setRangeText(text, start, end, "end");
      area.dispatchEvent(new Event("input", { bubbles: true }));
    }
  }

  /* The Tab key. With nothing selected it adds 4 spaces. With text selected it moves
     every selected line in by 4 spaces. Shift + Tab moves the lines back out. */
  function tab(area, back) {
    var from = area.selectionStart, to = area.selectionEnd, text = area.value;
    if (from === to && !back) { put(area, from, to, "    "); return; }
    var first = text.lastIndexOf("\n", from - 1) + 1;
    var lastFrom = to > from && text[to - 1] === "\n" ? to - 1 : to;     // a selection that ends at a line start
    var last = text.indexOf("\n", lastFrom);
    if (last < 0) { last = text.length; }
    var lines = text.slice(first, last).split("\n");
    var firstShift = 0;
    var moved = lines.map(function (line, index) {
      var next = back ? line.replace(/^ {1,4}/, "") : (line.trim() ? "    " + line : line);
      if (index === 0) { firstShift = next.length - line.length; }
      return next;
    }).join("\n");
    if (moved === text.slice(first, last)) { return; }
    put(area, first, last, moved);
    if (from === to) {
      var caret = Math.max(first, from + firstShift);
      area.setSelectionRange(caret, caret);
    } else {
      area.setSelectionRange(first, first + moved.length);
    }
  }

  /* Show where a mistake is: a flashing bar over the line and a badge on it.
     kind "colon": a big colon jumps in behind the end of the line.
     kind "indent": arrows push in at the start of the line. */
  function flag(area, line, kind) {
    var editor = area.parentNode, lines = area.value.split("\n");
    if (!editor || line < 1 || line > lines.length) { return; }
    var old = editor.querySelector(".mr-flag");
    if (old) { old.remove(); }
    editor.classList.add("mr-flag-host");                // first: the places below are measured from the editor
    var style = window.getComputedStyle(area), high = parseFloat(style.lineHeight) || 18;
    var mark = document.createElement("div");
    mark.className = "mr-flag mr-flag--" + kind;
    mark.setAttribute("aria-hidden", "true");
    mark.style.top = (area.offsetTop + parseFloat(style.paddingTop) + (line - 1) * high - area.scrollTop) + "px";
    mark.style.left = area.offsetLeft + "px";
    mark.style.width = area.clientWidth + "px";
    mark.style.height = high + "px";
    mark.style.fontFamily = style.fontFamily; mark.style.fontSize = style.fontSize; mark.style.lineHeight = high + "px";
    var text = lines[line - 1].replace(/\s+$/, ""), spaces = text.length - text.replace(/^ +/, "").length;
    // 1ch is one letter wide in the editor's font, so a part lands on the right letter.
    function part(className, column, words) {
      // The holder keeps the editor's letter size, whatever size the part inside it has.
      var holder = document.createElement("span"), node = document.createElement("span");
      holder.className = "mr-flag-at";
      holder.style.left = "calc(" + (parseFloat(style.paddingLeft) - area.scrollLeft) + "px + " + column + "ch)";
      node.className = className;
      node.textContent = words;
      holder.appendChild(node);
      mark.appendChild(holder);
    }
    if (kind === "colon") {
      part("mr-flag-sign", text.length, ":");
      part("mr-flag-word", text.length + 2, "COLON!");
    } else {
      part("mr-flag-sign", Math.max(0, spaces - 1.5), "⇥");
      part("mr-flag-word", text.length + 2, "INDENTATION FAIL!");
    }
    editor.appendChild(mark);
    window.setTimeout(function () { mark.remove(); }, 2600);
  }

  /* ---- Colours for the code. A text box can only show one colour, so the coloured
     code is drawn in a layer on top of it and the box's own letters are made invisible.
     The layer copies the box's font, place and scroll position, so every letter sits
     exactly on the letter it stands for. ---- */
  var KEYWORDS = /^(and|as|break|class|continue|def|del|elif|else|except|finally|for|from|if|import|in|is|not|or|pass|return|try|while|with)$/;
  var CONSTANTS = /^(True|False|None)$/;
  var TOKEN = /(#[^\n]*)|((?:[fFrRbB]{1,2})?(?:"""[\s\S]*?(?:"""|$)|'''[\s\S]*?(?:'''|$)|"(?:\\.|[^"\\\n])*"?|'(?:\\.|[^'\\\n])*'?))|(\b\d+(?:\.\d+)?\b)|([A-Za-z_]\w*)|([\s\S])/g;

  function escapeHtml(text) {
    return text.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  /* Python code as HTML: every part in a span that says what kind of part it is. */
  function paint(code) {
    var html = "", last = "", lastChar = "", match;
    TOKEN.lastIndex = 0;
    function span(kind, text) { return '<span class="mr-ink-' + kind + '">' + escapeHtml(text) + "</span>"; }
    while ((match = TOKEN.exec(code)) !== null) {
      var text = match[0];
      if (match[1]) { html += span("comment", text); }
      else if (match[2]) { html += span("string", text); }
      else if (match[3]) { html += span("number", text); }
      else if (match[4]) {
        var called = /^[ \t]*\(/.test(code.slice(TOKEN.lastIndex, TOKEN.lastIndex + 8));
        var kind = KEYWORDS.test(text) ? "keyword"
          : CONSTANTS.test(text) ? "constant"
            : last === "def" || called ? "function"
              : lastChar === "." ? "property"
                : text === "mc" ? "mc" : "name";
        html += span(kind, text);
      } else { html += escapeHtml(text); }
      if (/\S/.test(text)) { lastChar = text[text.length - 1]; last = match[4] ? text : ""; }
    }
    return html;
  }

  function colour(area) {
    if (area.mrInk) { return; }
    var layer = document.createElement("div"), ink = document.createElement("div");
    layer.className = "mr-ink"; ink.className = "mr-ink-text";
    layer.setAttribute("aria-hidden", "true");
    layer.appendChild(ink);
    area.mrInk = layer;
    area.classList.add("mr-inked");

    function place() {
      var host = area.parentNode;
      if (!host) { return; }
      if (layer.parentNode !== host) { host.classList.add("mr-ink-host"); host.insertBefore(layer, area.nextSibling); }
      var style = window.getComputedStyle(area);
      layer.style.left = (area.offsetLeft + area.clientLeft) + "px";
      layer.style.top = (area.offsetTop + area.clientTop) + "px";
      layer.style.width = area.clientWidth + "px";
      layer.style.height = area.clientHeight + "px";
      ["fontFamily", "fontSize", "fontWeight", "lineHeight", "letterSpacing", "tabSize", "whiteSpace", "overflowWrap", "wordBreak",
        "paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "textAlign"].forEach(function (name) { ink.style[name] = style[name]; });
      ink.style.width = /^pre$|nowrap/.test(style.whiteSpace) ? "max-content" : area.clientWidth + "px";
      ink.style.transform = "translate(" + (-area.scrollLeft) + "px, " + (-area.scrollTop) + "px)";
    }
    function draw() { ink.innerHTML = paint(area.value) + "\n"; place(); }

    // Code that sets area.value directly fires no event: catch that too.
    var own = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value");
    Object.defineProperty(area, "value", {
      configurable: true,
      get: function () { return own.get.call(area); },
      set: function (text) { own.set.call(area, text); draw(); }
    });
    area.addEventListener("input", draw);
    area.addEventListener("scroll", place);
    window.addEventListener("resize", place);
    if (typeof window.ResizeObserver === "function") { new window.ResizeObserver(place).observe(area); }
    if (document.fonts && document.fonts.ready) { document.fonts.ready.then(place); }
    draw();
  }

  /* ---- Text with code in it, for hints. Code is shown as code, and longer pieces get
     a copy button. Code is found in two ways: anything between `backticks`, and what
     clearly is code: mc.walk_forward(2), range(1, 5), up=0, while True: ---- */
  var CODE_START = /\bfor \w+ in range\([^)]*\):|\bwhile True:|\bmc\.[a-z_]+|\b(?:range|position_ahead)(?=\()|\b[a-z_]+=-?\w+\b/g;

  function codeEnd(text, end) {                           // take the brackets and what hangs on them: (1, up=2).name
    for (;;) {
      if (text[end] === "(") {
        var depth = 0, at = end;
        for (; at < text.length; at += 1) {
          if (text[at] === "(") { depth += 1; }
          if (text[at] === ")") { depth -= 1; if (!depth) { break; } }
        }
        if (at >= text.length) { return end; }
        end = at + 1;
      } else {
        var more = /^\.[a-z_]+/.exec(text.slice(end));
        if (!more) { return end; }
        end += more[0].length;
      }
    }
  }

  function copyText(text, button) {
    function done() { button.textContent = "✓"; window.setTimeout(function () { button.textContent = "⧉"; }, 1200); }
    function byHand() {
      var box = document.createElement("textarea");
      box.value = text; box.style.position = "fixed"; box.style.opacity = "0";
      document.body.appendChild(box); box.select();
      try { document.execCommand("copy"); done(); } catch (error) { /* no clipboard: nothing to do */ }
      box.remove();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) { navigator.clipboard.writeText(text).then(done, byHand); } else { byHand(); }
  }

  function rich(node, text) {
    node.textContent = "";
    function plain(words) { if (words) { node.appendChild(document.createTextNode(words)); } }
    function code(words) {
      var holder = document.createElement("span"), shown = document.createElement("code");
      holder.className = "mr-code";
      shown.innerHTML = paint(words);
      holder.appendChild(shown);
      if (words.length >= 8 || /[(:]/.test(words)) {      // short names like up=0 are quicker typed than copied
        var button = document.createElement("button");
        button.type = "button"; button.className = "mr-copy"; button.textContent = "⧉";
        button.title = "Copy this code"; button.setAttribute("aria-label", "Copy " + words);
        button.addEventListener("click", function () { copyText(words, button); });
        holder.appendChild(button);
      }
      node.appendChild(holder);
    }
    String(text).split(/`([^`]+)`/).forEach(function (part, index) {
      if (index % 2 === 1) { code(part); return; }
      var from = 0, match;
      CODE_START.lastIndex = 0;
      while ((match = CODE_START.exec(part)) !== null) {
        var end = /^(mc\.|range$|position_ahead$)/.test(match[0]) ? codeEnd(part, match.index + match[0].length) : match.index + match[0].length;
        plain(part.slice(from, match.index));
        code(part.slice(match.index, end));
        from = end; CODE_START.lastIndex = end;
      }
      plain(part.slice(from));
    });
  }

  /* Bring a message onto the screen when it is below (or above) what you can see. */
  function reveal(node) {
    if (!node || !node.getBoundingClientRect) { return; }
    var box = node.getBoundingClientRect();
    if (!box.height) { return; }
    if (box.bottom > window.innerHeight - 8 || box.top < 0) {
      var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      node.scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" });
    }
  }

  /* ---- Autocomplete: a small list under the cursor with what fits here.
     After "mc." the commands, after another dot what a spot or a block has, inside
     quotes the block names, and for a plain word the program's own variables.
     Arrow keys choose, Enter or Tab takes it, Esc closes the list.
     options: { commands: [{ name, note, end }], members: [...], blocks: [names], words: [names] } ---- */
  var WORDS = ["mc", "range(", "print(", "len(", "True", "False", "None", "while ", "for ", "if ", "elif ", "else:", "break", "continue", "not ", "and ", "or ", "in "];

  function complete(area, options) {
    var list = document.createElement("div"), items = [], chosen = 0, from = 0, open = false;
    var skip = "", skipAt = -1;                           // brackets just written for you: typing them again does nothing
    list.className = "mr-auto"; list.hidden = true;
    list.setAttribute("role", "listbox");
    document.body.appendChild(list);

    function close() { open = false; list.hidden = true; }
    function variables() {
      var found = {}, match, finder = /(?:^|\n)[ \t]*([A-Za-z_]\w*)[ \t]*(?:[-+*\/%]|\/\/)?=(?!=)|\bfor[ \t]+([A-Za-z_]\w*)[ \t]+in\b/g;
      while ((match = finder.exec(area.value)) !== null) { found[match[1] || match[2]] = true; }
      return Object.keys(found);
    }
    /* What fits at the cursor: { from, items } or null. */
    function find() {
      var caret = area.selectionStart, text = area.value;
      if (caret !== area.selectionEnd) { return null; }
      var lineStart = text.lastIndexOf("\n", caret - 1) + 1, before = text.slice(lineStart, caret), next = text.charAt(caret);
      if (/[A-Za-z0-9_]/.test(next)) { return null; }      // in the middle of a word: leave it alone
      var code = before.replace(/\\./g, "__"), quote = "", at;
      for (at = 0; at < code.length; at += 1) {
        if (quote) { if (code[at] === quote) { quote = ""; } }
        else if (code[at] === '"' || code[at] === "'") { quote = code[at]; }
        else if (code[at] === "#") { return null; }         // a comment
      }
      var match, made;
      if (quote) {
        match = /[a-z_]*$/.exec(before);
        if (!options.blocks || before.charAt(before.length - match[0].length - 1) !== quote) { return null; }
        // Only where a block name belongs: after block=, after a comma, in a list or a comparison. Not in a chat text.
        if (!/(block\s*=|,|\[|[=!]=|\bin)\s*$/.test(before.slice(0, before.length - match[0].length - 1))) { return null; }
        made = options.blocks.filter(function (name) { return name.indexOf(match[0]) === 0; })
          .concat(options.blocks.filter(function (name) { return match[0] && name.indexOf(match[0]) > 0; }))
          .map(function (name) { return { show: name, text: name + (next === quote ? "" : quote), kind: "block" }; });
        return { from: caret - match[0].length, items: made, exact: false };
      }
      if ((match = /\bmc\.([a-z_]*)$/.exec(before))) {
        made = options.commands.filter(function (one) { return one.name.indexOf(match[1]) === 0; })
          .map(function (one) { return { show: one.name, note: one.note || "", text: one.name + (next === "(" ? "" : one.end || "("), kind: "command" }; });
        return { from: caret - match[1].length, items: made };
      }
      if ((match = /[\w)\]]\.([a-z_]*)$/.exec(before))) {
        made = (options.members || []).filter(function (one) { return one.name.indexOf(match[1]) === 0; })
          .map(function (one) { return { show: one.name, note: one.note || "", text: one.name + (next === "(" ? "" : one.end || ""), kind: "part" }; });
        return { from: caret - match[1].length, items: made };
      }
      if ((match = /(^|[^\w.])([A-Za-z_]\w*)$/.exec(before))) {
        var word = match[2], names = variables().filter(function (name) { return name !== word || text.split(name).length > 2; });
        var inBrackets = before.split("(").length > before.split(")").length;
        var all = names.map(function (name) { return { show: name, text: name, kind: "name" }; })
          .concat(inBrackets ? (options.words || []).map(function (name) { return { show: name, text: name, kind: "word" }; }) : [])
          .concat(WORDS.map(function (name) {
            var cut = (next === "(" && /\($/.test(name)) || (next === " " && / $/.test(name)) || (next === ":" && /:$/.test(name));
            return { show: name.trim(), text: cut ? name.slice(0, -1) : name, kind: "python" };
          }));
        made = all.filter(function (one) { return one.show.indexOf(word) === 0; });
        if (made.some(function (one) { return one.show === word || one.text === word; })) { return null; }   // already a whole word
        return { from: caret - word.length, items: made };
      }
      return null;
    }
    function place() {
      var style = window.getComputedStyle(area), box = area.getBoundingClientRect();
      var text = area.value.slice(0, from), line = text.split("\n").length - 1, column = text.length - (text.lastIndexOf("\n") + 1);
      var canvas = complete.canvas || (complete.canvas = document.createElement("canvas")), pen = canvas.getContext("2d");
      pen.font = style.fontWeight + " " + style.fontSize + " " + style.fontFamily;
      var wide = pen.measureText("0").width, high = parseFloat(style.lineHeight) || 18;
      var x = box.left + area.clientLeft + parseFloat(style.paddingLeft) + column * wide - area.scrollLeft;
      var y = box.top + area.clientTop + parseFloat(style.paddingTop) + (line + 1) * high - area.scrollTop;
      list.style.left = Math.max(4, Math.min(x, window.innerWidth - list.offsetWidth - 8)) + "px";
      list.style.top = (y + list.offsetHeight > window.innerHeight - 4 ? y - high - list.offsetHeight : y) + "px";
    }
    function draw() {
      list.textContent = "";
      items.forEach(function (item, index) {
        var row = document.createElement("div");
        row.className = "mr-auto-row mr-auto-row--" + item.kind + (index === chosen ? " mr-auto-row--on" : "");
        row.setAttribute("role", "option");
        row.appendChild(document.createTextNode(item.show));
        if (item.note) { var note = document.createElement("span"); note.className = "mr-auto-note"; note.textContent = item.note; row.appendChild(note); }
        row.addEventListener("mousedown", function (event) { event.preventDefault(); chosen = index; take(); });
        list.appendChild(row);
      });
      var on = list.children[chosen];
      if (on && on.scrollIntoView) { on.scrollIntoView({ block: "nearest" }); }
    }
    function look() {
      var found = find();
      if (!found || !found.items.length) { close(); return; }
      items = found.items.slice(0, 40); from = found.from; chosen = 0; open = true;
      list.hidden = false;
      draw(); place();
    }
    /* Is the list still about the place where the cursor is? The cursor may have been
       moved with the mouse since the list opened. */
    function fits() {
      var found = open ? find() : null;
      return Boolean(found && found.from === from && found.items.length);
    }
    function take() {
      var item = items[chosen], still = fits();
      close();
      if (!item || !still) { return; }
      complete.taking = true; put(area, from, area.selectionStart, item.text); complete.taking = false;
      var tail = /(\(\)|\(|["'])$/.exec(item.text);
      skip = tail ? tail[0] : ""; skipAt = area.selectionStart;
    }
    area.addEventListener("input", function (event) {
      // Only while typing or deleting letters, not after a paste or an undo.
      if (event.inputType && !/^(insertText|deleteContentBackward|insertCompositionText)$/.test(event.inputType)) { close(); return; }
      if (complete.taking) { return; }
      look();
    });
    area.addEventListener("keydown", function (event) {
      /* The list just wrote a bracket or a quote. Typing the same sign now would double it. */
      if (skip && event.key.length === 1 && !event.ctrlKey && !event.metaKey) {
        if (area.selectionStart === skipAt && area.selectionEnd === skipAt && event.key === skip.charAt(0)) {
          event.preventDefault(); event.stopImmediatePropagation();
          skip = skip.slice(1);
          return;
        }
        skip = "";
      }
      if (!open) { return; }
      if (!fits()) { close(); return; }                   // the cursor is somewhere else now: the key works as always
      if (event.key === "ArrowDown" || event.key === "ArrowUp") {
        chosen = (chosen + (event.key === "ArrowDown" ? 1 : items.length - 1)) % items.length;
        draw();
      } else if (event.key === "Enter" || event.key === "Tab") {
        if (event.shiftKey) { close(); return; }
        take();
      } else if (event.key === "Escape") { close(); }
      else { if (/^(ArrowLeft|ArrowRight|Home|End|PageUp|PageDown)$/.test(event.key)) { close(); } return; }
      event.preventDefault();
      event.stopImmediatePropagation();
    }, true);
    area.addEventListener("blur", close);
    area.addEventListener("mousedown", close);
    // The page may move while you type (an error message scrolls into view): the list moves along.
    window.addEventListener("scroll", function (event) { if (open && !list.contains(event.target)) { place(); } }, true);
    window.addEventListener("resize", close);
  }

  window.MinecraftRemoteEditor = { complete: complete, reveal: reveal, put: put, tab: tab, flag: flag, colour: colour, paint: paint, rich: rich };
})();
