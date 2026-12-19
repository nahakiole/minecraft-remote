/* The alarms for the Practice page. The indentation alarm is a falling buzz and a voice
   that says "Indentation fail". The colon alarm is a siren and a voice that shouts
   "Colon!". Made with the Web Audio API and the browser's own voice, no sound files.
   They stay quiet when the speed quiz has its sound switched off. */
(function () {
  "use strict";
  var context = null;

  function muted() {
    try { return Boolean(JSON.parse(window.localStorage.getItem("minecraft-remote-python-quiz") || "{}").muted); } catch (error) { return false; }
  }

  function wake() {
    var Audio = window.AudioContext || window.webkitAudioContext;
    if (!context && Audio) { context = new Audio(); }
    if (context && context.state === "suspended") { context.resume(); }
    return context;
  }

  function speak(words, pitch, rate) {
    try {
      if (window.speechSynthesis && window.SpeechSynthesisUtterance) {
        var voice = new window.SpeechSynthesisUtterance(words);
        voice.lang = "en-US"; voice.pitch = pitch; voice.rate = rate; voice.volume = 1;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(voice);
      }
    } catch (error) { /* no voice here: the sound is enough */ }
  }

  /* Is a line of this program moved in wrongly? The line after a colon must be moved in
     further, and every other line must match a line above it. */
  window.MinecraftRemoteIndentWrong = function (text) {
    var levels = [0], afterColon = false, lines = String(text).split("\n");
    for (var i = 0; i < lines.length; i += 1) {
      var code = lines[i].replace(/#.*$/, "").replace(/\s+$/, "");
      if (!code.trim()) { continue; }
      if (/^ *\t/.test(code)) { return true; }
      var indent = code.length - code.replace(/^ +/, "").length;
      if (afterColon) {
        if (indent <= levels[levels.length - 1]) { return true; }
        levels.push(indent);
      } else {
        while (levels.length > 1 && indent < levels[levels.length - 1]) { levels.pop(); }
        if (indent !== levels[levels.length - 1]) { return true; }
      }
      afterColon = /:$/.test(code);
    }
    return false;
  };

  window.MinecraftRemoteColonAlarm = function () {
    if (muted()) { return; }
    try {
      if (wake()) {
        var oscillator = context.createOscillator(), gain = context.createGain(), now = context.currentTime;
        oscillator.type = "sawtooth";
        oscillator.frequency.setValueAtTime(500, now);
        oscillator.frequency.exponentialRampToValueAtTime(1400, now + 0.18);
        oscillator.frequency.exponentialRampToValueAtTime(700, now + 0.45);
        gain.gain.setValueAtTime(0.0001, now);
        gain.gain.exponentialRampToValueAtTime(0.16, now + 0.03);
        gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.5);
        oscillator.connect(gain); gain.connect(context.destination);
        oscillator.start(now); oscillator.stop(now + 0.55);
      }
    } catch (error) { /* no sound here */ }
    speak("Colon!", 1.8, 1.2);
  };

  window.MinecraftRemoteIndentFail = function () {
    if (muted()) { return; }
    try {
      if (wake()) {
        var now = context.currentTime;
        [[330, 0], [247, 0.13], [165, 0.26]].forEach(function (note) {
          var oscillator = context.createOscillator(), gain = context.createGain(), begin = now + note[1];
          oscillator.type = "sawtooth";
          oscillator.frequency.setValueAtTime(note[0], begin);
          oscillator.frequency.exponentialRampToValueAtTime(note[0] * 0.8, begin + 0.16);
          gain.gain.setValueAtTime(0.0001, begin);
          gain.gain.exponentialRampToValueAtTime(0.1, begin + 0.01);
          gain.gain.exponentialRampToValueAtTime(0.0001, begin + 0.17);
          oscillator.connect(gain); gain.connect(context.destination);
          oscillator.start(begin); oscillator.stop(begin + 0.2);
        });
      }
    } catch (error) { /* no sound here */ }
    speak("Indentation fail", 0.7, 0.95);
  };
})();
