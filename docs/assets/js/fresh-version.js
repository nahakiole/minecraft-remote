/* The version number in the top right comes from GitHub. The theme asks for it once
   and then keeps the answer for as long as the tab stays open, so an old tab shows
   an old version for days. This throws the kept answer away when it is more than an
   hour old. The theme then asks GitHub again on the next page. */
(function () {
  "use strict";
  var STAMP = "minecraft-remote-version-asked", HOUR = 60 * 60 * 1000;
  try {
    var store = window.sessionStorage, asked = Number(store.getItem(STAMP)) || 0;
    if (Date.now() - asked < HOUR) { return; }
    Object.keys(store).forEach(function (key) { if (/__source$/.test(key)) { store.removeItem(key); } });
    store.setItem(STAMP, String(Date.now()));
  } catch (error) { /* no storage: the theme asks every time anyway */ }
})();
