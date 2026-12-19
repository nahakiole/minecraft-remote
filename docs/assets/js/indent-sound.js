/* The indentation alarm for the Practice page: a falling buzz and a voice that says
   "Indentation fail". Made with the Web Audio API and the browser's own voice, no
   sound files. It stays quiet when the speed quiz has its sound switched off. */
(function () {
  "use strict";
  var context = null;

  function muted() {
    try { return Boolean(JSON.parse(window.localStorage.getItem("minecraft-remote-python-quiz") || "{}").muted); } catch (error) { return false; }
  }

  window.MinecraftRemoteIndentFail = function () {
    if (muted()) { return; }
    try {
      var Audio = window.AudioContext || window.webkitAudioContext;
      if (!context && Audio) { context = new Audio(); }
      if (context) {
        if (context.state === "suspended") { context.resume(); }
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
    try {
      if (window.speechSynthesis && window.SpeechSynthesisUtterance) {
        var voice = new window.SpeechSynthesisUtterance("Indentation fail");
        voice.lang = "en-US"; voice.pitch = 0.7; voice.rate = 0.95; voice.volume = 1;
        window.speechSynthesis.cancel();
        window.speechSynthesis.speak(voice);
      }
    } catch (error) { /* no voice here: the buzz is enough */ }
  };
})();
