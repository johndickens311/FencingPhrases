import random, time, sys
import pyttsx3

# ---------- Weighted command sets ----------
ADVANCING = {
    "Advance": 0.22,
    "Double advance": 0.12,
    "Advance, pause, advance": 0.10,
    "Half advance": 0.06,

    "Advance, lunge": 0.16,
    "Advance, advance, lunge": 0.08,
    "Half advance, lunge": 0.07,
    "Advance, check, lunge": 0.07,

    "Advance, fleche": 0.06,
    "Cross step forward, fleche": 0.03,
    "Balestra, lunge": 0.03,
}

RETREATING = {
    "Retreat": 0.28,
    "Double retreat": 0.14,
    "Retreat, pause, retreat": 0.10,
    "Half retreat": 0.06,

    "Retreat, lunge": 0.16,
    "Retreat, retreat, lunge": 0.08,
    "Half retreat, lunge": 0.07,
    "Retreat, check, lunge": 0.06,

    "Retreat, fleche": 0.03,
    "Offline retreat, lunge": 0.02,
}

# ---------- Complexity model (beats per command) ----------
BEATS = {
    "Advance": 1.0,
    "Double advance": 2.0,
    "Advance, pause, advance": 3.0,
    "Half advance": 0.75,

    "Advance, lunge": 1.8,
    "Advance, advance, lunge": 2.6,
    "Half advance, lunge": 1.5,
    "Advance, check, lunge": 2.2,

    "Advance, fleche": 2.0,
    "Cross step forward, fleche": 2.4,
    "Balestra, lunge": 2.2,

    "Retreat": 1.0,
    "Double retreat": 2.0,
    "Retreat, pause, retreat": 3.0,
    "Half retreat": 0.75,

    "Retreat, lunge": 1.9,
    "Retreat, retreat, lunge": 2.7,
    "Half retreat, lunge": 1.6,
    "Retreat, check, lunge": 2.2,

    "Retreat, fleche": 2.1,
    "Offline retreat, lunge": 2.3,
}

def weighted_choice(options_dict):
    cmds, w = zip(*options_dict.items())
    return random.choices(cmds, weights=w, k=1)[0]

# ---------- Tempo & timing ----------
class Tempo:
    def __init__(self, bpm=96, beat_jitter=0.07, cmd_jitter=0.10,
                 min_gap=0.6, max_gap=6.0):
        self.bpm = bpm
        self.beat_jitter = beat_jitter
        self.cmd_jitter = cmd_jitter
        self.min_gap = min_gap
        self.max_gap = max_gap

    def seconds_per_beat(self):
        base = 60.0 / self.bpm
        return base * random.uniform(1 - self.beat_jitter, 1 + self.beat_jitter)

    def movement_time(self, command):
        beats = BEATS.get(command, 1.5)
        spb = self.seconds_per_beat()
        t = beats * spb
        t *= random.uniform(1 - self.cmd_jitter, 1 + self.cmd_jitter)
        return max(self.min_gap, min(t, self.max_gap))

# ---------- pyttsx3 TTS ----------
def init_tts(preferred_rate=180, volume=1.0, preferred_voice_substr=None):

    engine = pyttsx3.init()
    engine.setProperty("rate", preferred_rate)   # words per minute
    engine.setProperty("volume", volume)         # 0.0 to 1.0

    if preferred_voice_substr:
        for v in engine.getProperty("voices"):
            name = (v.name or "").lower()
            if preferred_voice_substr.lower() in name:
                engine.setProperty("voice", v.id)
                break
    return engine

def estimate_tts_seconds(text, rate_wpm):
    # crude but effective: duration ≈ words / wpm * 60
    words = max(1, len(text.split()))
    return (words / max(60, rate_wpm)) * 60.0


# ---------- Session loop ----------
def run_session(
    mode="mix", minutes=3, tempo=Tempo(bpm=100),
    advance_bias=0.55, voice_hint=None
):
    engine = init_tts(preferred_rate=180, preferred_voice_substr=voice_hint)
    rate = engine.getProperty("rate")  # actual wpm the engine uses

    choose_adv = lambda: weighted_choice(ADVANCING)
    choose_ret = lambda: weighted_choice(RETREATING)

    start = time.time()
    while time.time() - start < minutes * 60:
        if mode == "advance":
            cmd = choose_adv()
        elif mode == "retreat":
            cmd = choose_ret()
        else:
            cmd = choose_adv() if random.random() < advance_bias else choose_ret()

        # Speak
        print(cmd)               # keep prints for debugging
        engine.say(cmd)
        engine.runAndWait()      # blocks until audio finishes

        # Compute how much *additional* time to wait for movement
        move_needed = tempo.movement_time(cmd)
        spoken = estimate_tts_seconds(cmd, rate_wpm=rate)
        remaining = max(0.0, move_needed - spoken)

        time.sleep(remaining)

if __name__ == "__main__":
    # Example: 3-minute mixed session, slight press
    run_session(mode="mix", minutes=3, tempo=Tempo(bpm=104), advance_bias=0.6)
