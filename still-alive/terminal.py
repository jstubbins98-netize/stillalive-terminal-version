"""Small ANSI terminal adapter; no graphical window or curses dependency."""
import os
import shutil
import sys


def clear_terminal():
    """Clear the visible terminal on launch without touching redirected output."""
    if not sys.stdout.isatty():
        return
    if os.name == "nt":
        import subprocess

        subprocess.run(["cmd", "/c", "cls"], check=True)
    else:
        sys.stdout.write("\033[2J\033[H")
        sys.stdout.flush()


class Terminal:
    def __enter__(self):
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise RuntimeError("Run this program in an interactive terminal, not an output panel.")
        size = shutil.get_terminal_size()
        if size.columns < 80 or size.lines < 25:
            raise RuntimeError("Enlarge your terminal to at least 80 columns by 25 rows, then rerun.")
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes

            self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            self.kernel.GetStdHandle.argtypes = [wintypes.DWORD]
            self.kernel.GetStdHandle.restype = wintypes.HANDLE
            self.kernel.GetConsoleMode.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
            self.kernel.SetConsoleMode.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            self.handle = self.kernel.GetStdHandle(-11)
            mode = wintypes.DWORD()
            if not self.kernel.GetConsoleMode(self.handle, ctypes.byref(mode)):
                raise RuntimeError("Use Windows Terminal or a console with ANSI support.")
            self.saved_mode = mode.value
            if not self.kernel.SetConsoleMode(self.handle, mode.value | 0x0004):
                raise RuntimeError("Could not enable ANSI terminal output.")
        else:
            import termios
            import tty

            self.saved_mode = termios.tcgetattr(sys.stdin.fileno())
            tty.setcbreak(sys.stdin.fileno())
        try:
            sys.stdout.write("\033[0;97;40m\033[2J\033[H\033[?25l\033[?7l")
            sys.stdout.flush()
        except BaseException:
            self.__exit__(None, None, None)
            raise
        return self

    def read_key(self):
        if os.name == "nt":
            import msvcrt

            if msvcrt.kbhit():
                key = msvcrt.getwch()
                if key in ("\x00", "\xe0"):
                    msvcrt.getwch()
                    return ""
                return key.lower()
        else:
            import select

            if select.select([sys.stdin], [], [], 0)[0]:
                return os.read(sys.stdin.fileno(), 1).decode(errors="ignore").lower()
        return ""

    def draw(self, changes, status):
        parts = []
        for change in changes:
            if change.row == 0:
                parts.append("\033[2J\033[H")
            elif 1 <= change.row <= 24 and 1 <= change.column <= 80:
                text = change.text[:81 - change.column]
                parts.append(f"\033[{change.row};{change.column}H{text}")
        parts.append(f"\033[25;1H\033[2K{status[:80]}")
        sys.stdout.write("".join(parts))
        sys.stdout.flush()

    def __exit__(self, *_):
        try:
            sys.stdout.write("\033[25;1H\033[2K\033[0m\033[?7h\033[?25h")
            sys.stdout.flush()
        finally:
            if os.name == "nt":
                self.kernel.SetConsoleMode(self.handle, self.saved_mode)
            else:
                import termios

                termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, self.saved_mode)
