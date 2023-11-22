#!/usr/bin/env python3
"""Play Bad Apple!! from this repository's git log at 30 frames a second, in any terminal.

It runs the same command as the video,
    git -c "log.graphColors=#f0f0f0,#404040" log --graph --all --date-order --format="%h %s"
and prints git's own output page by page (109 lines = one frame), but without less:
- every frame is drawn in place at the top of the screen in one write, nothing scrolls;
- git writes a colour code around every lane character (about 90 KB a page); here a code is written only
  where a visible character changes colour, and the spaces between the lanes take none;
- frames are timed by the clock, not by key repeat; if the terminal falls behind, frames are skipped so the
  picture keeps time with the song.
The characters and colours on screen are exactly the ones git prints. There is no picture in this file.

Usage:  python play.py [--fps 30] [--bench] [--repo DIR]
  --bench   no clock: draw every frame as fast as the terminal can, then print the frame rate it managed
  --repo    the repository to play (default: the folder this file is in)
Only the standard library: Python 3.6 or newer, nothing to install.
"""
import argparse
import functools
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

CMD = ["git", "-c", "log.graphColors=#f0f0f0,#404040", "log", "--graph", "--all", "--date-order",
       "--color=always", "--format=%h %s"]
PAGE = 109                      # lines per frame: a 110-row terminal in less (less keeps the last row)
ROWS = PAGE + 1                 # + one status row
SGR = re.compile(r"\x1b\[([0-9;]*)m")
ESC = "\x1b["


def code(c):
    return ESC + "m" if c is None else f"{ESC}0;{c}m"


def run(text, cur, shown, out):
    """Append TEXT, which git drew in colour CUR; switch the terminal's colour (SHOWN) only for text that
    has more than spaces in it. Returns the colour the terminal is left in."""
    if text:
        if cur != shown and text.strip(" "):
            out.append(code(cur))
            shown = cur
        out.append(text)
    return shown


@functools.lru_cache(maxsize=1 << 16)
def graph(prefix):
    """The coloured start of a line (the graph): (encoded text, git's colour, terminal's colour) at its end.
    Cached: the same graph row repeats all over the log, only the hash after it changes."""
    out, cur, shown, pos = [], None, None, 0
    for m in SGR.finditer(prefix):
        shown = run(prefix[pos:m.start()], cur, shown, out)
        cur = None if m.group(1) in ("", "0") else m.group(1)
        pos = m.end()
    return "".join(out), cur, shown


def encode(line):
    """One line of git's output -> the same characters in the same colours, with fewer colour codes."""
    k = line.rfind(ESC)
    cut = line.find("m", k) + 1 if k >= 0 else 0
    text, cur, shown = graph(line[:cut])
    out = [text]
    shown = run(line[cut:], cur, shown, out)     # the hash and the subject: git gives them no codes
    if shown is not None:
        out.append(ESC + "m")
    out.append(ESC + "K")                       # clear what the previous frame left on this row
    return "".join(out)


def reader(proc, q):
    """git's output -> screens of PAGE lines: page 0 (the history), the frames, and at the end the log
    scrolled line by line until 'Initial commit' is the bottom line, as the video does with the arrow key."""
    prev, cur = None, []
    for raw in proc.stdout:
        line = raw.decode("utf-8", "replace").rstrip("\r\n")
        cur.append(encode(line))
        if SGR.sub("", line).endswith(" Initial commit"):
            window = (prev or []) + cur          # the screen shows prev: move it down one line at a time
            tops = range(1, len(window) - PAGE + 1) if prev else [max(len(window) - PAGE, 0)]
            for top in tops:
                q.put(("scroll", window[top:top + PAGE]))
            break
        if len(cur) == PAGE:
            q.put(("page", cur))
            prev, cur = cur, []
    q.put(("end", None))


def enable_vt():
    if os.name == "nt":                         # the Windows console reads escape codes only when asked to
        import ctypes
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)
        mode = ctypes.c_uint32()
        if k.GetConsoleMode(h, ctypes.byref(mode)):
            k.SetConsoleMode(h, mode.value | 0x0004)


def wait_for_size(out):
    while True:
        rows = shutil.get_terminal_size().lines
        if rows >= ROWS:
            return
        out.write(f"{ESC}H{ESC}2J Make the terminal at least {ROWS} rows high (now {rows}): Ctrl+minus "
                  f"or Ctrl+mouse wheel makes the font smaller.")
        out.flush()
        time.sleep(0.3)


def screen(lines, status):
    """One frame in one write: synchronized update (terminals that know it show it whole), home, lines."""
    return f"{ESC}?2026h{ESC}H" + "\r\n".join(lines) + f"\r\n{ESC}2m{status}{ESC}m{ESC}K{ESC}?2026l"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--bench", action="store_true", help="no clock: draw every frame as fast as possible")
    ap.add_argument("--repo", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()

    enable_vt()
    out = sys.stdout
    proc = subprocess.Popen(CMD, stdout=subprocess.PIPE, bufsize=1 << 20, cwd=a.repo)
    q = queue.Queue(maxsize=600)
    threading.Thread(target=reader, args=(proc, q), daemon=True).start()

    out.write(f"{ESC}?1049h{ESC}?7l{ESC}?25l")   # own screen (like less), no line wrap, no cursor
    n = drawn = skipped = 0
    t0 = el = None
    try:
        wait_for_size(out)
        kind, lines = q.get()
        if kind == "end":
            raise SystemExit("git printed nothing: run this inside the cloned repository")
        out.write(screen(lines, " Enter: play    q, Enter: quit") + f"{ESC}?25h")
        out.flush()
        if input().strip().lower().startswith("q"):
            return
        out.write(f"{ESC}?25l")
        t0, spf = time.perf_counter(), 1.0 / a.fps
        while True:
            kind, lines = q.get()
            if kind == "end":
                break
            n += 1
            if not a.bench:
                late = time.perf_counter() - (t0 + n * spf)
                if late < 0:
                    time.sleep(-late)
                elif late > spf and kind == "page":
                    skipped += 1                    # behind the clock: skip a frame to keep time
                    continue
            drawn += 1
            el = time.perf_counter() - t0
            out.write(screen(lines, f" frame {n:5d}   {drawn / el if el > 0 else 0:5.1f} frames a second   "
                                    f"skipped {skipped}"))
            out.flush()
        el = time.perf_counter() - t0
        out.write(f"{ESC}{ROWS};1H{ESC}2m {drawn} of {n} screens drawn in {el:.1f} s, {drawn / el:.1f} a "
                  f"second, skipped {skipped}.   Enter: quit{ESC}m{ESC}K{ESC}?25h")
        out.flush()
        input()
    except KeyboardInterrupt:
        pass
    finally:
        proc.kill()
        out.write(f"{ESC}m{ESC}?7h{ESC}?25h{ESC}?1049l")
        out.flush()
        if drawn and el:
            print(f"{drawn} of {n} screens drawn in {el:.1f} s ({drawn / el:.1f} a second), {skipped} skipped")


if __name__ == "__main__":
    main()
