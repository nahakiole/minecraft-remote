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

  window.MinecraftRemoteEditor = { reveal: reveal, put: put, tab: tab, flag: flag, colour: colour, paint: paint, rich: rich };
})();
