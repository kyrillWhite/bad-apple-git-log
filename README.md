# Bad Apple!! in `git log --graph`

This repository has two files, this README and a small player, `play.py`. Everything else is history:
738,725 commits on 19,090 branches, and when git prints that history, it plays Bad Apple!!.

Video: https://youtu.be/QXS0KiWYo6c

## Play it

1. Clone it (about 124 MB):

   ```sh
   git clone https://github.com/kyrillWhite/bad-apple-git-log.git
   cd bad-apple-git-log
   ```

2. Make your terminal at least **110 rows** high and 100 columns wide. A smaller font helps: Ctrl+minus in
   most terminals.

3. Run the player (Python 3, nothing to install; `python3` on macOS and Linux):

   ```sh
   python play.py
   ```

   The first page is the history of this repository. Press Enter, and it plays at 30 frames a second, the
   frame rate of the original.

### Or with git alone

```sh
git -c "log.graphColors=#f0f0f0,#404040" log --graph --all --date-order --format="%h %s"
```

`log.graphColors` gives the branch lanes two colours, a bright one and a dark one. A clone does not copy
repository settings, so they are on the command line. Keep the quotes: PowerShell breaks the command without
them.

Git opens the log in `less`, the terminal must be exactly 110 rows high. Press Space once to get to frame 0,
then **hold Space**: every key repeat turns one page, and one page is one frame. `q` quits.

These are the same pages, but slower than the video. Git writes a colour code around every character of the
graph, about 100 KB a page, and less has the terminal scroll a whole page for each one. Most terminals can't
do that 30 times a second: the classic Windows console turns 2 or 3 pages a second.

### What play.py does

It runs the command above and prints git's output itself, without less:

- every frame (109 lines) is drawn in place, in one write, so nothing scrolls;
- a colour code goes only where a visible character changes colour, and none on the spaces between the
  lanes: a page is about 20 KB instead of 100 KB;
- the frames follow the clock, 30 a second. If your terminal falls behind, a frame is skipped, so the
  picture keeps time with the song.

There is no picture in it: every character on the screen is one git printed, in the colour git gave it.
The classic Windows console that turns 2 or 3 pages a second in less draws over 100 frames a second this way.
`python play.py --bench` draws as fast as your terminal can and tells you how fast that was.

## What you are looking at

- Every frame is 109 lines of the log, one page of a 110-row terminal (less keeps the last row for itself).
- The 40 lanes of the graph are the columns of a 40x30 picture. A lane is a white pixel while git draws it
  in the bright colour and a black pixel while it is dark; the commits on a lane switch its colour.
- The mess at the top of every frame (49 of its 109 lines) is where the lanes get repainted. Git won't let
  you say "paint this column white": a column changes colour only when a commit lands on its branch, and
  each commit takes a whole line of the log, so git repaints just one column per line. Before every picture
  it repaints each column that has to change, one after another: that is the staircase above the image.
  Without it, bits of the previous frame would stay in the next one. Nothing is hidden: it is printed like
  the rest.
- On the right of every commit line is its hash, and the frame number marks where each frame starts.

## The other windows

The other terminals in the video are git too. Each is a tag in this repository, a history of its own:

| Window   | Command                            | Lines per frame | Terminal height |
|----------|------------------------------------|-----------------|-----------------|
| karaoke  | `git log --format=%s lyrics`       | 7               | 8 rows          |
| stats    | `git log --format=%s stats`        | 5               | 6 rows          |
| progress | `git log --format=%s progress`     | 1               | 2 rows          |

The tags are dated before the picture, so `git log --all` prints the picture first and the tags after its
last frame.

Stats and progress count what the picture's log has printed so far: commits, merges, size. Before frame 0
they have a few extra blocks for the start of the video (nothing printed yet, then the first page as the
font gets smaller), and after the last frame one block for each line the video scrolls down to the end
card. The totals show when the root commit does.

The karaoke is timed by hand. There were no syllable timings for this song anywhere, so I played it slowed
down and tapped a key on each of its 652 syllables, over 11 passes, and took the median of the taps.

## The apples

5 apples are hidden in the video, not counting the one that bounces over the lyrics.

## Credits

- Bad Apple!!: ZUN, Touhou Project
- Bad Apple!! feat. nomico: Alstroemeria Records; lyrics: Haruka Shimotsuki (the `lyrics` tag has them in
  romaji)
- Original shadow art animation: Anira

This is a fan work.

Made by LeRegant. Support: https://boosty.to/leregant
