"""
Sound for the Going Down remix.

All sounds are generated with plain Python (wave + math), so there are no
downloads and no licensing questions. If you want your own music, drop a file
named music.ogg, music.mp3 or music.wav into the assets/ folder and it will
be used instead of the generated loop.

If pygame is not installed or audio fails to start, the game still runs,
just silently.
"""

import math
import os
import random
import sys
import wave
from array import array

SAMPLE_RATE = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(HERE, "assets")
SOUND_DIR = os.path.join(ASSET_DIR, "sounds")


def _wave_value(kind, phase):
    """One sample of a simple waveform. phase is in cycles (0 to 1)."""
    p = phase % 1.0
    if kind == "square":
        return 1.0 if p < 0.5 else -1.0
    if kind == "triangle":
        return 4 * abs(p - 0.5) - 1
    if kind == "noise":
        return random.uniform(-1, 1)
    return math.sin(2 * math.pi * p)  # sine


def _tone(freq_start, freq_end, duration, volume=0.4, kind="square"):
    """A tone that slides from freq_start to freq_end with a fade-out."""
    n = int(SAMPLE_RATE * duration)
    samples = []
    phase = 0.0
    for i in range(n):
        t = i / n
        freq = freq_start + (freq_end - freq_start) * t
        phase += freq / SAMPLE_RATE
        fade = (1 - t) ** 1.5
        samples.append(_wave_value(kind, phase) * volume * fade)
    return samples


def _silence(duration):
    return [0.0] * int(SAMPLE_RATE * duration)


def _write_wav(path, samples):
    data = array("h", (int(max(-1.0, min(1.0, s)) * 32767) for s in samples))
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(data.tobytes())


def _music_loop():
    """A short retro loop: bass line plus a square-wave arpeggio in A minor."""
    bpm = 130
    step = 60.0 / bpm / 2  # eighth notes
    arp = [220.00, 261.63, 329.63, 261.63, 220.00, 261.63, 329.63, 440.00,
           196.00, 246.94, 293.66, 246.94, 196.00, 246.94, 293.66, 392.00,
           174.61, 220.00, 261.63, 220.00, 174.61, 220.00, 261.63, 349.23,
           164.81, 207.65, 246.94, 207.65, 164.81, 207.65, 246.94, 329.63]
    bass = [110.00] * 8 + [98.00] * 8 + [87.31] * 8 + [82.41] * 8
    out = []
    for a, b in zip(arp, bass):
        lead = _tone(a, a, step, volume=0.10, kind="square")
        low = _tone(b, b, step, volume=0.16, kind="triangle")
        out.extend(x + y for x, y in zip(lead, low))
    return out


def generate_all(force=False):
    """Create the WAV files if they do not exist yet."""
    os.makedirs(SOUND_DIR, exist_ok=True)
    jobs = {
        "jump.wav": lambda: _tone(300, 800, 0.15, 0.35, "square"),
        "land.wav": lambda: [a + b for a, b in zip(
            _tone(140, 60, 0.12, 0.45, "triangle"),
            _tone(300, 100, 0.12, 0.20, "noise"))],
        "stage_up.wav": lambda: (_tone(523, 523, 0.10, 0.35) + _tone(659, 659, 0.10, 0.35)
                                 + _tone(784, 784, 0.10, 0.35) + _tone(1047, 1047, 0.25, 0.35)),
        "game_over.wav": lambda: (_tone(440, 330, 0.18, 0.4, "triangle") + _tone(330, 220, 0.18, 0.4, "triangle")
                                  + _tone(220, 110, 0.40, 0.4, "triangle")),
        "music_loop.wav": _music_loop,
    }
    for name, make in jobs.items():
        path = os.path.join(SOUND_DIR, name)
        if force or not os.path.exists(path):
            _write_wav(path, make())


class SoundFX:
    def __init__(self, enabled=True):
        self.ok = False
        self.sounds = {}
        if not enabled:
            return
        try:
            import pygame
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1)
            generate_all()
            for name in ("jump", "land", "stage_up", "game_over"):
                self.sounds[name] = pygame.mixer.Sound(os.path.join(SOUND_DIR, name + ".wav"))
            self.pygame = pygame
            self.ok = True
        except Exception as err:  # no pygame, no audio device, etc.
            print("Sound disabled:", err)

    def play(self, name):
        if self.ok and name in self.sounds:
            self.sounds[name].play()

    def start_music(self):
        if not self.ok:
            return
        track = os.path.join(SOUND_DIR, "music_loop.wav")
        for ext in ("ogg", "mp3", "wav"):  # your own music wins
            custom = os.path.join(ASSET_DIR, "music." + ext)
            if os.path.exists(custom):
                track = custom
                break
        try:
            self.pygame.mixer.music.load(track)
            self.pygame.mixer.music.set_volume(0.5)
            self.pygame.mixer.music.play(-1)
        except Exception as err:
            print("Music disabled:", err)

    def stop_music(self):
        if self.ok:
            self.pygame.mixer.music.stop()


if __name__ == "__main__":
    generate_all(force=True)
    print("Sounds written to", SOUND_DIR)
