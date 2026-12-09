/**
 * Browser Speech Synthesis & Web Audio warning generator with deduplication.
 */

let lastSpokenAt = {};
let audioCtx = null;

function playTone(severity) {
  try {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (!AudioContextClass) return;
    if (!audioCtx) audioCtx = new AudioContextClass();
    if (audioCtx.state === "suspended") audioCtx.resume();

    const now = audioCtx.currentTime;
    const playBeep = (freq, startOffset, duration) => {
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = severity === "CRITICAL" ? "sawtooth" : "sine";
      osc.frequency.setValueAtTime(freq, now + startOffset);
      gain.gain.setValueAtTime(0.001, now + startOffset);
      gain.gain.exponentialRampToValueAtTime(0.18, now + startOffset + 0.02);
      gain.gain.exponentialRampToValueAtTime(0.001, now + startOffset + duration);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start(now + startOffset);
      osc.stop(now + startOffset + duration);
    };

    if (severity === "CRITICAL") {
      playBeep(960, 0, 0.14);
      playBeep(1240, 0.18, 0.18);
    } else {
      playBeep(680, 0, 0.14);
    }
  } catch {
    // Web Audio unavailable or blocked until user gesture
  }
}

export function triggerAlertAudio(alert, enabled = true) {
  if (!enabled || !alert) return;

  const key = alert.event_type || alert.event_name || "ALERT";
  const now = Date.now();
  const cooldownMs = alert.severity === "CRITICAL" ? 5000 : 8000;
  if (lastSpokenAt[key] && now - lastSpokenAt[key] < cooldownMs) {
    return;
  }
  lastSpokenAt[key] = now;

  playTone(alert.severity);

  try {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
      const text =
        alert.severity === "CRITICAL"
          ? `Critical alert. ${alert.event_name}. ${alert.recommended_action}`
          : `Warning. ${alert.event_name}.`;
      const utter = new SpeechSynthesisUtterance(text);
      utter.rate = 1.05;
      utter.pitch = alert.severity === "CRITICAL" ? 1.1 : 1.0;
      utter.volume = 1.0;
      window.speechSynthesis.speak(utter);
    }
  } catch {
    // ignore speech errors
  }
}

export function unlockBrowserAudio() {
  try {
    const AudioContextClass = window.AudioContext || window.webkitAudioContext;
    if (AudioContextClass && !audioCtx) {
      audioCtx = new AudioContextClass();
    }
    if (audioCtx && audioCtx.state === "suspended") {
      audioCtx.resume();
    }
  } catch {
    // ignore
  }
}
