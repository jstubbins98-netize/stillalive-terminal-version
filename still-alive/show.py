"""Python translation of the BASIC text, caret, credits and artwork routines."""
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np

from midi_audio import Note


@dataclass
class Draw:
    time: float
    row: int
    column: int
    text: str


class Show:
    def __init__(self, data: dict):
        self.data = data
        self.events: list[Draw] = []
        self.anchors: list[tuple[float, int]] = []
        self.time = 0.0
        self.tempo = 120
        self.posx, self.posy = 3, 2
        self.row, self.column = 1, 1
        self.lineno, self.credno = 0, 1
        self.text = ""
        self.run()

    def draw(self, row, column, text):
        self.events.append(Draw(self.time, row, column, text))

    def clear(self):
        # A sentinel clears all 80 x 25 characters.
        self.draw(0, 0, "")
        self.row, self.column = 1, 1

    def credits(self):
        if self.credno - 3 == 195 or self.lineno > 6:
            self.lineno = 0
            for row in range(2, 9):
                self.draw(row, 42, " " * 36)
        if 3 < self.credno <= 203:
            self.draw(2 + self.lineno, 42, self.data["credits"][self.credno - 3])
            self.lineno += 1
        self.credno += 1

    def type_text(self, pause_length=None):
        for char in self.text:
            self.draw(self.posy, self.posx, char + "_")
            self.posx += 1
            if pause_length:
                self.time += 240 / self.tempo / pause_length

    def run(self):
        for op, *args in self.data["operations"]:
            if op == "clear":
                self.clear()
            elif op == "print":
                text, newline = args
                self.draw(self.row, self.column, text)
                self.column += len(text)
                if newline:
                    self.row += 1
                    self.column = 1
            elif op == "set":
                setattr(self, args[0], args[1])
            elif op == "text":
                self.text = args[0]
            elif op == "tempo":
                self.tempo = args[0]
            elif op == "wait":
                duration, pitch = args
                self.time += duration
                if pitch is not None:
                    # BASIC prints the following syllable after blocking PLAY.
                    self.anchors.append((self.time, pitch))
            elif op == "credits":
                self.credits()
            elif op == "clrcaret":
                self.time += 240 / self.tempo / 64
                self.draw(self.posy, self.posx, " ")
                self.posx = 3
                self.credits()
            elif op == "clrtext":
                for row in range(2, 24):
                    self.draw(row, 3, " " * 35)
            elif op == "fasttext":
                self.type_text()
            elif op == "slowtext":
                self.type_text(26)
            elif op == "slowertext":
                self.type_text(10)
            elif op in self.data["art"]:
                for row, col, text in self.data["art"][op]:
                    self.draw(row, col, text)
            else:
                raise ValueError(f"Unknown show operation: {op}")

    def synchronize(self, notes: list[Note], duration: float, lead_in: float):
        """Align matching melody phrases, interpolate the intervening visuals.

        Sequence alignment skips accompaniment notes and tolerates differences
        between arrangements. Audio timing is never stretched or changed.
        """
        lowest = min(pitch for _, pitch in self.anchors)
        melody = [n for n in notes if n.pitch >= lowest and n.channel != 9]
        # Weighted sequence alignment, rather than contiguous phrase matching:
        # accompaniment often interleaves the melody in this single-track MIDI.
        rows, cols = len(self.anchors), len(melody)
        score = np.zeros((rows + 1, cols + 1))
        direction = np.zeros((rows + 1, cols + 1), dtype=np.uint8)
        score[:, 0] = -np.arange(rows + 1)
        score[0, :] = -0.025 * np.arange(cols + 1)
        direction[1:, 0], direction[0, 1:] = 1, 2
        for i, (old_time, pitch) in enumerate(self.anchors, 1):
            for j, note in enumerate(melody, 1):
                proximity = abs(old_time / self.time - note.start / duration)
                match = 2 - proximity if pitch == note.pitch else -2
                choices = (score[i-1, j-1] + match,
                           score[i-1, j] - 1, score[i, j-1] - 0.025)
                move = max(range(3), key=choices.__getitem__)
                score[i, j], direction[i, j] = choices[move], move
        pairs = []
        i, j = rows, cols
        while i or j:
            move = direction[i, j]
            if move == 0:
                if self.anchors[i-1][1] == melody[j-1].pitch:
                    pairs.append((i-1, j-1))
                i, j = i-1, j-1
            elif move == 1:
                i -= 1
            else:
                j -= 1
        source, target = [0.0], [0.0]
        matched = 0
        for old_index, new_index in reversed(pairs):
            old = self.anchors[old_index][0]
            new = melody[new_index].start + lead_in
            if old > source[-1] and new > target[-1]:
                source.append(old)
                target.append(new)
                matched += 1
        source.append(self.time)
        target.append(max(duration + lead_in + 0.08, target[-1] + 0.1))
        for event in self.events:
            event.time = float(np.interp(event.time, source, target))
        self.duration = target[-1]
        return matched


def load_show(path: Path, notes: list[Note], duration: float, lead_in: float):
    show = Show(json.loads(path.read_text()))
    matched = show.synchronize(notes, duration, lead_in)
    return show, matched
