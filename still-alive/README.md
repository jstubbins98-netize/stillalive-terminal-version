# Still Alive — Python / 8-bit MIDI

A Python port of the supplied **STILLALI.BAS**, originally created by
**Hudson Green (HUDSONGREEN.COM)**. It preserves the original 80-column
layout, text, typewriter routines, credit sequence, page clears, caret,
and all ten ASCII illustrations.

The original QBASIC melody is **not played**. Instead, the supplied
**Portal – Still Alive MIDI** is rendered as polyphonic square-wave
audio, with MIDI note lengths, velocities and tempo changes preserved.
No soundfont, piano synthesizer, MIDI hardware or internet connection is needed.
The sound is chiptune/8-bit-style; the output uses 16-bit PCM for clean playback.

## Run on your computer

Use **Python 3.12 (recommended), 3.11 or 3.10**, an interactive ANSI terminal at least
**80 columns by 25 rows**, and an audio device.
Extract the complete folder first, then open a terminal in it:

### Automatic setup on macOS or Linux

```sh
bash setup.sh
```

The script creates (or reuses) `.venv` beside the program, installs the
dependencies there, and then asks **“Run Still Alive now? [y/N]”**.
Only `y` or `yes` starts playback. Enter, any other answer, or closed input
leaves the program stopped. No administrator privileges or manual activation
are needed. A supported Python with `venv` support must already be installed.
Setup updates pip and installs prebuilt packages only; it needs internet access.
It deliberately selects Python 3.10–3.12 rather than newer versions to avoid
audio-library compilation problems.

You can run the script from another directory and pass player options:

```sh
bash /path/to/still-alive/setup.sh --volume 0.4
```

### Manual setup

```sh
python -m pip install --only-binary=:all: -r requirements.txt
python still_alive.py
```

On systems where Python is named `python3`, use that instead.
Make sure that command points to a supported Python version.
The original ASCII terminal layout and artwork appear directly in your
terminal; no graphical window is opened. Each launch clears the visible
terminal before loading messages appear, including launches from `setup.sh`.
Music plays automatically after
the short report-header introduction. Audio is synthesized in memory;
no WAV file is written and there is no export mode.
Run locally to hear the music through your speakers; a remote shell does
not stream its audio to your computer.

**Controls:** Space pauses/resumes both music and visuals; R restarts;
Escape, Q or Ctrl+C quits. At the end, the program returns to your shell.
Keep the terminal at least 80 by 25 throughout playback. Windows Terminal,
macOS Terminal and standard Linux terminals are supported.

```sh
python still_alive.py --volume 0.4
```

### If setup previously failed with Python 3.15 on macOS

Pygame 2.6.x fails to compile against Python 3.15. Compiler output may also
show mixed Intel/Apple Silicon SDL library warnings. Installing more SDL
libraries will not fix the Python API incompatibility.

1. Install Python 3.12 for your Mac from python.org.
2. Extract the updated ZIP into a **fresh folder**, so the old `.venv` is not reused.
3. Run `bash setup.sh` in that folder.

The script also checks the standard macOS Python 3.12 installation paths.
An existing incompatible `.venv` is never deleted or modified automatically.
You can keep the previous folder as a backup.

## Translation details

- `setup.sh`: isolated dependency setup and confirmation before playback.
- `still_alive.py`: automatic audio playback, controls and command-line entry point.
- `terminal.py`: terminal positioning, keyboard input and cleanup.
- `show.py`: Python versions of the BASIC drawing, text and credit routines.
- `show_data.json`: all original text/art and the translated show sequence.
- `midi_audio.py`: MIDI reading and square-wave synthesis.
- `still_alive.mid`: the supplied MIDI, unchanged.
- `tools/convert_source.py`: reproducible one-time converter. The player does
  **not** require QBASIC or the original `.BAS` file.

The BASIC note timings are retained only as visual timing cues. Matching
melody phrases anchor those cues to the supplied MIDI; intervening events are
interpolated. This improves synchronization across the different arrangements,
but it is not a hand-authored, syllable-perfect lyric transcription.
The supplied MIDI mixes melody and accompaniment in one track; alignment
matches the original pitch sequence while skipping accompaniment notes.
All 1,232 notes are included in audio playback.

`--midi another.mid` can play other synchronous MIDI files, but the original
Still Alive text/art remains unchanged and lyric alignment is intended for
the bundled arrangement. MIDI instrument programs are deliberately ignored.
This lightweight renderer is not a general-purpose MIDI synthesizer: pitch
bends, modulation and effects are not implemented.

Song/character credits remain as in the supplied program, including
Jonathan Coulton and Ellen McLain. No ownership of the original material
is claimed.
