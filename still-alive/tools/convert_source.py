"""One-time conversion of Hudson Green's supplied BASIC into portable show data.

The delivered player does not execute or need the BASIC source.
"""
import json
from pathlib import Path
import re
import sys


def convert(source: Path, destination: Path):
    lines = source.read_text(encoding="ascii").splitlines()
    credits = [""] * 201
    for line in lines:
        match = re.fullmatch(r'CRARRAY\((\d+)\) = "(.*)"', line)
        if match:
            credits[int(match[1])] = match[2]
    art = {}
    for block in re.finditer(r"SUB (\w+)\n(.*?)END SUB", "\n".join(lines), re.S):
        name, body = block.groups()
        if name in {"APLABS", "ATOM", "RADIATION", "BHEART", "FIRE",
                    "CHECK", "EXPLODE", "BLKMESA", "CAKE", "GLADOS"}:
            art[name.lower()] = [
                [int(y), int(x), text]
                for y, x, text in re.findall(
                    r'LOCATE (\d+), (\d+)\nPRINT "(.*)"', body
                )
            ]
    ops = []
    tempo, octave, length = 120, 4, 4
    started = False
    for raw in lines:
        line = raw.strip()
        if line.startswith("SUB "):
            break
        if line == "CLS":
            started = True
        if not started or not line or line.startswith(("REM", "'")) or line.endswith(":"):
            continue
        if line == "CLS":
            ops.append(["clear"])
        elif line.startswith("COLOR "):
            continue
        elif match := re.fullmatch(r'PRINT "(.*)"(;?)', line):
            ops.append(["print", match[1], not bool(match[2])])
        elif match := re.fullmatch(r'(POSX|POSY|LINENO) = (\d+)', line):
            ops.append(["set", match[1].lower(), int(match[2])])
        elif match := re.fullmatch(r'TEXT\$? = "(.*)"', line):
            ops.append(["text", match[1]])
        elif match := re.fullmatch(r'PLAY "(.*)"', line):
            # Translate PLAY into timing only. No original sound is retained.
            music = re.sub(r"\s+", "", match[1].upper())
            while music:
                token = re.match(r"([TOL]\d+|[A-G][#+-]?\d*\.?|P\d+\.?)", music)
                if not token:
                    raise ValueError(f"Unsupported PLAY token: {music!r}")
                s = token[0]
                music = music[len(s):]
                if s[0] == "T":
                    tempo = int(s[1:])
                elif s[0] == "O":
                    octave = int(s[1:])
                elif s[0] == "L":
                    length = int(s[1:])
                else:
                    number = re.search(r"\d+", s)
                    duration = 240 / tempo / (int(number[0]) if number else length)
                    if s.endswith("."):
                        duration *= 1.5
                    pitch = None
                    if s[0] != "P":
                        # Supplied MIDI melody is two octaves above BASIC.
                        pitch = 12 * (octave + 3) + dict(
                            C=0, D=2, E=4, F=5, G=7, A=9, B=11
                        )[s[0]]
                        if "#" in s or "+" in s:
                            pitch += 1
                        if "-" in s:
                            pitch -= 1
                    ops.append(["wait", duration, pitch])
            ops.append(["tempo", tempo])
        elif line.lower() in art or line in {
            "SLOWTEXT", "SLOWERTEXT", "FASTTEXT", "CLRCARET", "CLRTEXT", "CREDITS"
        }:
            ops.append([line.lower()])
        else:
            raise ValueError(f"Untranslated BASIC statement: {line}")
    destination.write_text(json.dumps(
        {"attribution": "Original QBASIC program by Hudson Green (HUDSONGREEN.COM)",
         "credits": credits, "art": art, "operations": ops},
        ensure_ascii=True, indent=1
    ) + "\n")
    print(f"Converted {len(ops)} operations, {len(art)} illustrations, 200 credits.")


if __name__ == "__main__":
    convert(Path(sys.argv[1]), Path(sys.argv[2]))
