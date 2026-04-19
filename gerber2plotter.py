#!/usr/bin/env python3
"""Convert Gerber directly into Graphtec cutter commands (no PDF/bitmap)."""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Tuple

from graphtec import Graphtec
from gerber_reader import GerberCutOptions, extract_cut_paths
import optimize


def _parse_pair(value: str) -> Tuple[float, float]:
    parts = value.split(",")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("Expected value in form x,y")
    return float(parts[0]), float(parts[1])


def _parse_list(value: str) -> List[float]:
    return [float(item) for item in value.split(",") if item]


def _write_debug_log(debug_path: Path, strokes: List[List[Tuple[float, float]]]) -> None:
    lines = [f"Extracted strokes: {len(strokes)}"]
    if not strokes:
        lines.append("No paths extracted. Check Gerber contents or parser errors.")
    else:
        lines.extend(
            f"Stroke {idx}: " + " -> ".join(f"({x:.4f},{y:.4f})" for x, y in stroke)
            for idx, stroke in enumerate(strokes, start=1)
        )
    debug_path.write_text("\n".join(lines) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Cut SMT stencils from a Gerber file using a Graphtec cutter.",
    )
    parser.add_argument("gerber", help="Gerber file to cut")
    parser.add_argument("--offset", type=_parse_pair, default=(4.0, 0.5))
    parser.add_argument("--border", type=_parse_pair, default=(1.0, 1.0))
    parser.add_argument("--matrix", type=_parse_pair, nargs=2, default=[(1.0, 0.0), (0.0, 1.0)])
    parser.add_argument("--speed", type=_parse_list, default=[2.0, 2.0])
    parser.add_argument("--force", type=_parse_list, default=[8.0, 30.0])
    parser.add_argument("--cut_mode", type=int, default=0, choices=[0, 1])
    parser.add_argument("--media_size", type=_parse_pair, default=(12.0, 11.0))
    parser.add_argument("--rotate", type=float, default=0.0)
    parser.add_argument("--arc_segments", type=int, default=32)
    parser.add_argument(
        "--blade_overlap",
        type=float,
        default=0.001,
        help="Blade overlap compensation in inches (default: 0.001)",
    )
    parser.add_argument(
        "--debug_log",
        default="debug.log",
        help="Write extracted path list to this file (default: debug.log)",
    )

    args = parser.parse_args()

    matrix = (
        args.matrix[0][0],
        args.matrix[0][1],
        args.matrix[1][0],
        args.matrix[1][1],
    )

    strokes = extract_cut_paths(
        args.gerber,
        options=GerberCutOptions(arc_segments=args.arc_segments),
    )
    _write_debug_log(Path(args.debug_log), strokes)
    strokes = optimize.rotate(strokes, args.rotate)
    strokes = optimize.justify(strokes)
    max_x, max_y = optimize.max_extent(strokes)

    border_path = [
        (-args.border[0], -args.border[1]),
        (max_x + args.border[0], -args.border[1]),
        (max_x + args.border[0], max_y + args.border[1]),
        (-args.border[0], max_y + args.border[1]),
    ]

    cutter = Graphtec()
    cutter.set(media_size=args.media_size)
    cutter.set(offset=(args.offset[0] + args.border[0] + 0.5, args.offset[1] + args.border[1] + 0.5))
    cutter.set(matrix=matrix)
    cutter.set(blade_overlap=args.blade_overlap)
    cutter.start()

    if args.cut_mode == 0:
        lines = optimize.optimize(strokes, args.border)
        for speed, force in zip(args.speed, args.force):
            cutter.set(speed=speed, force=force)
            for line in lines:
                cutter.line(*line)
            if args.border != (0.0, 0.0):
                cutter.closed_path(border_path)
    else:
        for speed, force in zip(args.speed, args.force):
            cutter.set(speed=speed, force=force)
            for stroke in strokes:
                cutter.closed_path(stroke)
            if args.border != (0.0, 0.0):
                cutter.closed_path(border_path)

    cutter.end()


if __name__ == "__main__":
    main()