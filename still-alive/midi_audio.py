"""Read MIDI timing and synthesize polyphonic, chiptune-style square waves."""
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

import mido
import numpy as np

SAMPLE_RATE = 32000


@dataclass(frozen=True)
class Note:
    start: float
    end: float
    pitch: int
    velocity: int
    channel: int
    volume: float


def read_midi(path: Path) -> tuple[list[Note], float]:
    """Mido merges tracks and applies the entire tempo map, in seconds."""
    midi = mido.MidiFile(path)
    if midi.type == 2:
        raise ValueError("Asynchronous MIDI format 2 is not supported.")
    active = defaultdict(deque)
    sustained = defaultdict(list)
    pedal = defaultdict(bool)
    volume = defaultdict(lambda: 1.0)
    expression = defaultdict(lambda: 1.0)
    notes = []
    now = 0.0

    def close(channel, pitch, entry):
        start, velocity, gain = entry
        if now > start:
            notes.append(Note(start, now, pitch, velocity, channel, gain))

    for msg in midi:
        now += msg.time
        if msg.is_meta:
            continue
        channel = getattr(msg, "channel", 0)
        if msg.type == "note_on" and msg.velocity:
            active[channel, msg.note].append(
                (now, msg.velocity, volume[channel] * expression[channel])
            )
        elif msg.type == "note_off" or (msg.type == "note_on" and not msg.velocity):
            queue = active[channel, msg.note]
            if queue:
                entry = queue.popleft()
                if pedal[channel]:
                    sustained[channel].append((msg.note, entry))
                else:
                    close(channel, msg.note, entry)
        elif msg.type == "control_change":
            if msg.control == 7:
                volume[channel] = msg.value / 127
            elif msg.control == 11:
                expression[channel] = msg.value / 127
            elif msg.control == 64:
                pedal[channel] = msg.value >= 64
                if not pedal[channel]:
                    for pitch, entry in sustained.pop(channel, []):
                        close(channel, pitch, entry)
            elif msg.control in (120, 123):
                for (ch, pitch), entries in active.items():
                    if ch == channel:
                        while entries:
                            close(ch, pitch, entries.popleft())
                for pitch, entry in sustained.pop(channel, []):
                    close(channel, pitch, entry)
    for (channel, pitch), entries in active.items():
        for entry in entries:
            close(channel, pitch, entry)
    for channel, entries in sustained.items():
        for pitch, entry in entries:
            close(channel, pitch, entry)
    if not notes:
        raise ValueError("The MIDI file contains no playable notes.")
    return sorted(notes, key=lambda n: (n.start, -n.pitch)), now


def synthesize(notes: list[Note], duration: float, lead_in: float = 0) -> np.ndarray:
    """All MIDI notes, not piano patches. Short envelopes suppress clicks.

    Square waves create the 8-bit timbre; 16-bit PCM avoids excessive noise.
    Global peak normalization retains dynamics without clipping polyphony.
    """
    mix = np.zeros(int((duration + lead_in + 0.08) * SAMPLE_RATE) + 1, np.float32)
    rng = np.random.default_rng(0)
    for note in notes:
        start = round((lead_in + note.start) * SAMPLE_RATE)
        held = max(1, round((note.end - note.start) * SAMPLE_RATE))
        release = round(0.012 * SAMPLE_RATE)
        size = min(held + release, len(mix) - start)
        if size <= 0:
            continue
        t = np.arange(size, dtype=np.float32) / SAMPLE_RATE
        frequency = 440 * 2 ** ((note.pitch - 69) / 12)
        if note.channel == 9:
            # Percussion uses a decaying noise voice, as on classic chips.
            voice = rng.choice(np.array([-1, 1], np.float32), size)
            voice *= np.exp(-t * 22)
        else:
            voice = np.where((t * frequency) % 1 < 0.5, 1.0, -1.0)
        envelope = np.ones(size, np.float32)
        attack = min(round(0.003 * SAMPLE_RATE), size)
        envelope[:attack] = np.linspace(0, 1, attack)
        if size > held:
            envelope[held:] = np.linspace(1, 0, size - held)
        mix[start:start + size] += (
            voice * envelope * (note.velocity / 127) * note.volume
        )
    peak = float(np.max(np.abs(mix)))
    if peak:
        mix *= 0.80 / peak
    return (mix * 32767).astype("<i2")


