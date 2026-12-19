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

  window.MinecraftRemoteEditor = { put: put, tab: tab };
})();
