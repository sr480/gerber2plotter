# Gerber2Plotter (Python 3)

Direct Gerber-to-Graphtec cutter pipeline using **pygerber**.

This project is a forked modernization of the original
[pmonta/gerber2graphtec](https://github.com/pmonta/gerber2graphtec) tooling.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

```bash
python gerber2plotter.py path/to/paste.gbr > output.prn
```

Common options:

```bash
python gerber2plotter.py path/to/paste.gbr \
  --offset 4.0,0.5 \
  --border 1,1 \
  --matrix 1,0 0,1 \
  --speed 2,2 \
  --force 8,30 \
  --rotate 0 \
  --arc_segments 32 \
  --debug_log debug.log \
  > output.prn
```

Pipe output to the device node (Linux) or use `file2graphtec` tool to send the output to the cutter.

## Notes

- Parses Gerber files directly with **pygerber**.
- Cut paths are extracted from line/arc/region draw commands and fed into the same
  optimization logic used by the original `gerber2graphtec`.
- A debug log listing all extracted strokes is written to `debug.log` by default.
- Coordinates are converted from Gerber millimeters to inches before sending to the
  Graphtec protocol layer (matching the original cutter scaling).

## Fork & Contribution Notes

- Original repository: [pmonta/gerber2graphtec](https://github.com/pmonta/gerber2graphtec)
- This fork focuses on a Python 3 workflow and direct Gerber parsing (no PDF/bitmap
  conversion). If you want upstream improvements, please open issues or PRs in the
  original repository as well.