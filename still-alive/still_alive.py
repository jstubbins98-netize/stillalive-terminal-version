#!/usr/bin/env python3
"""Still Alive — Hudson Green's QBASIC show, ported to Python.

Run: python still_alive.py
Music starts automatically; the original show appears in your terminal.
"""
import argparse
import os
from pathlib import Path
import sys
import time

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from midi_audio import SAMPLE_RATE, read_midi, synthesize
from show import load_show
from terminal import Terminal, clear_terminal

ROOT = Path(__file__).resolve().parent
DEFAULT_MIDI = ROOT / "still_alive.mid"


def run_player(pcm, show, volume: float):
    import pygame

    # Only the mixer is used: the ASCII show runs in the actual terminal.
    try:
        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
        except pygame.error as error:
            raise RuntimeError(
                f"Could not open an audio device: {error}. "
                "Run on a computer with a working audio output."
            ) from error
        sound = pygame.mixer.Sound(buffer=pcm.tobytes())
        sound.set_volume(volume)
        with Terminal() as terminal:
            channel = sound.play()
            if channel is None:
                raise RuntimeError("No audio playback channel available.")
            pointer = 0
            paused = False
            pause_at = 0.0
            origin = time.perf_counter()
            while True:
                key = terminal.read_key()
                if key in ("\x1b", "q"):
                    break
                if key == "r":
                    channel.stop()
                    channel = sound.play()
                    if channel is None:
                        raise RuntimeError("No audio playback channel available.")
                    pointer, paused = 0, False
                    origin = time.perf_counter()
                elif key == " ":
                    if paused:
                        origin += time.perf_counter() - pause_at
                        channel.unpause()
                    else:
                        pause_at = time.perf_counter()
                        channel.pause()
                    paused = not paused
                elapsed = (pause_at if paused else time.perf_counter()) - origin
                start = pointer
                while pointer < len(show.events) and show.events[pointer].time <= elapsed:
                    pointer += 1
                state = "PAUSED" if paused else "PLAYING"
                terminal.draw(show.events[start:pointer],
                              f"{state} | Space: pause   R: restart   Esc/Q: quit")
                if elapsed >= show.duration and not channel.get_busy():
                    break
                time.sleep(1 / 60)
    finally:
        pygame.mixer.quit()


def main():
    clear_terminal()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--midi", type=Path, default=DEFAULT_MIDI, help="MIDI input file")
    parser.add_argument("--volume", type=float, default=0.65, help="Volume, 0 to 1 (default: 0.65)")
    args = parser.parse_args()
    if not 0 <= args.volume <= 1:
        parser.error("--volume must be between 0 and 1")
    try:
        notes, duration = read_midi(args.midi)
        # A short lead-in lets the original report header type out before music.
        lead_in = 3.0
        print(f"Loaded {len(notes):,} MIDI notes; {duration:.2f} seconds.")
        pcm = synthesize(notes, duration, lead_in)
        show, matches = load_show(ROOT / "show_data.json", notes, duration, lead_in)
        print(f"Aligned {matches} melody notes with the original show.")
        run_player(pcm, show, args.volume)
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, RuntimeError, EOFError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
