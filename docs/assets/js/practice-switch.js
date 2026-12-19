/* The practice page holds several kinds of exercises. This shows one kind at
   a time, with a row of buttons to switch. The address (#quiz, #walk, ...)
   says which one is open, so a link can point at a kind. */
(function () {
  "use strict";
  var STORE = "minecraft-remote-practice-kind";
  /* One picture per kind, by the id of its panel. */
  var ICONS = {
    quiz: "M7 2v11h3v9l7-12h-4l4-8z",
    predict: "M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5zM12 17c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5zm0-8c-1.66 0-3 1.34-3 3s1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z",
    finish: "M20.5 11H19V7c0-1.1-.9-2-2-2h-4V3.5C13 2.12 11.88 1 10.5 1S8 2.12 8 3.5V5H4c-1.1 0-1.99.9-1.99 2v3.8H3.5c1.49 0 2.7 1.21 2.7 2.7s-1.21 2.7-2.7 2.7H2V20c0 1.1.9 2 2 2h3.8v-1.5c0-1.49 1.21-2.7 2.7-2.7 1.49 0 2.7 1.21 2.7 2.7V22H17c1.1 0 2-.9 2-2v-4h1.5c1.38 0 2.5-1.12 2.5-2.5S21.88 11 20.5 11z",
    fix: "M22.7 19l-9.1-9.1c.9-2.3.4-5-1.5-6.9-2-2-5-2.4-7.4-1.3L9 6 6 9 1.6 4.7C.4 7.1.9 10.1 2.9 12.1c1.9 1.9 4.6 2.4 6.9 1.5l9.1 9.1c.4.4 1 .4 1.4 0l2.3-2.3c.5-.4.5-1.1.1-1.4z",
    walk: "M13.5 5.5c1.1 0 2-.9 2-2s-.9-2-2-2-2 .9-2 2 .9 2 2 2zM9.8 8.9L7 23h2.1l1.8-8 2.1 2v6h2v-7.5l-2.1-2 .6-3C14.8 12 16.8 13 19 13v-2c-1.9 0-3.5-1-4.3-2.4l-1-1.6c-.4-.6-1-1-1.7-1-.3 0-.5.1-.8.1L6 8.3V13h2V9.6l1.8-.7",
    computer: "M15 9H9v6h6V9zm-2 4h-2v-2h2v2zm8-2V9h-2V7c0-1.1-.9-2-2-2h-2V3h-2v2h-2V3H9v2H7c-1.1 0-2 .9-2 2v2H3v2h2v2H3v2h2v2c0 1.1.9 2 2 2h2v2h2v-2h2v2h2v-2h2c1.1 0 2-.9 2-2v-2h2v-2h-2v-2h2zm-4 6H7V7h10v10z",
    playground: "M21 16.5c0 .38-.21.71-.53.88l-7.9 4.44c-.16.12-.36.18-.57.18s-.41-.06-.57-.18l-7.9-4.44A.99.99 0 0 1 3 16.5v-9c0-.38.21-.71.53-.88l7.9-4.44c.16-.12.36-.18.57-.18s.41.06.57.18l7.9 4.44c.32.17.53.5.53.88v9zM12 4.15 6.04 7.5 12 10.85l5.96-3.35L12 4.15zM5 15.91l6 3.38v-6.71L5 9.21v6.7zm14 0v-6.7l-6 3.37v6.71l6-3.38z"
  };

  function start() {
    var panels = Array.prototype.slice.call(document.querySelectorAll(".pp-panel"));
    if (!panels.length || document.querySelector(".pp-switch")) { return; }
    var bar = document.createElement("div");
    bar.className = "pp-switch";
    bar.setAttribute("role", "tablist");
    bar.setAttribute("aria-label", "Kind of practice");
    var buttons = panels.map(function (panel) {
      var node = document.createElement("button");
      node.type = "button";
      node.className = "pp-kind pp-kind--" + panel.id;
      node.innerHTML = '<span class="pp-kind-icon"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="' +
        (ICONS[panel.id] || "") + '"/></svg></span>';
      var label = document.createElement("span");
      label.className = "pp-kind-name";
      label.textContent = panel.dataset.name;
      node.appendChild(label);
      node.setAttribute("role", "tab");
      node.addEventListener("click", function () {
        show(panel, true);
        /* Bring the buttons to the top, so the whole exercise is on the screen. */
        var calm = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        bar.scrollIntoView({ behavior: calm ? "auto" : "smooth", block: "start" });
      });
      bar.appendChild(node);
      return node;
    });
    panels[0].parentNode.insertBefore(bar, panels[0]);

    function show(panel, remember) {
      panels.forEach(function (other, index) {
        other.hidden = other !== panel;
        buttons[index].classList.toggle("pp-kind--current", other === panel);
        buttons[index].setAttribute("aria-selected", other === panel ? "true" : "false");
      });
      if (remember) {
        try { window.localStorage.setItem(STORE, panel.id); } catch (error) { /* private mode */ }
        if (window.history.replaceState) { window.history.replaceState(null, "", "#" + panel.id); }
      }
    }

    /* The address can name a kind, or a heading inside one. */
    function fromAddress() {
      var target = window.location.hash ? document.getElementById(decodeURIComponent(window.location.hash.slice(1))) : null;
      var panel = target && target.closest(".pp-panel");
      if (!panel) { return false; }
      show(panel, false);
      if (target !== panel) { target.scrollIntoView(); }
      return true;
    }

    if (!fromAddress()) {
      var stored = null;
      try { stored = window.localStorage.getItem(STORE); } catch (error) { /* private mode */ }
      var last = stored && document.getElementById(stored);
      show(last && last.classList.contains("pp-panel") ? last : panels[0], false);
    }
    window.addEventListener("hashchange", fromAddress);
  }

  if (window.document$ && window.document$.subscribe) {
    window.document$.subscribe(start);
  } else if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
