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
  --blade_overlap 0.001 \
  --debug_log debug.log \
  > output.prn
```

### Parameter Reference

- `--offset x,y`: Cutter origin offset in **inches** (default: `4.0,0.5`).
- `--border x,y`: Border around Gerber bounding box in **inches** (default: `1,1`).
- `--matrix a,b c,d`: 2x2 linear transform for calibration (default identity).
- `--speed s1[,s2...]`: Cutter speed per pass (default: `2,2`).
- `--force f1[,f2...]`: Cutter force per pass (default: `8,30`).
- `--cut_mode 0|1`: `0` for precision (line optimization), `1` for faster closed paths.
- `--media_size x,y`: Media size in **inches** (default: `12,11`).
- `--rotate deg`: Rotate geometry counterclockwise in degrees (default: `0`).
- `--arc_segments n`: Segment count for arc approximation (default: `32`).
- `--blade_overlap n`: Knife overlap compensation in **inches** (default: `0.001`).
- `--debug_log path`: Debug output path (default: `debug.log`).

Pipe output to the device node (Linux) or use `file2graphtec` tool to send the output to the cutter.

To disable border cutting entirely, pass `--border 0,0`.

## Notes

- Parses Gerber files directly with **pygerber**.
- Cut paths are extracted from line/arc/region draw commands and fed into the same
  optimization logic used by the original `gerber2graphtec`.
- A debug log listing all extracted strokes is written to `debug.log` by default.
- Coordinates are converted from Gerber millimeters to inches before sending to the
  Graphtec protocol layer (matching the original cutter scaling).
- Blade overlap compensation is configurable with `--blade_overlap` (inches).

## Fork & Contribution Notes

- Original repository: [pmonta/gerber2graphtec](https://github.com/pmonta/gerber2graphtec)
- This fork focuses on a Python 3 workflow and direct Gerber parsing (no PDF/bitmap
  conversion). If you want upstream improvements, please open issues or PRs in the
  original repository as well.