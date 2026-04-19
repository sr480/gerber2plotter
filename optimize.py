"""Utilities for optimizing paths for Graphtec cutters."""

from __future__ import annotations

import math
from typing import Iterable, List, Sequence, Tuple

Point = Tuple[float, float]
Stroke = List[Point]
Line = Tuple[float, float, float, float]


def rotate(strokes: Sequence[Stroke], theta: float) -> List[Stroke]:
    """Rotate all geometry counterclockwise by theta degrees."""
    ang = theta * (math.pi / 180.0)
    rotated: List[Stroke] = []
    for stroke in strokes:
        transformed: Stroke = []
        for x, y in stroke:
            nx = x * math.cos(ang) - y * math.sin(ang)
            ny = x * math.sin(ang) + y * math.cos(ang)
            transformed.append((nx, ny))
        rotated.append(transformed)
    return rotated


def justify(strokes: Sequence[Stroke]) -> List[Stroke]:
    """Shift geometry so that the minimum x/y are at (0, 0)."""
    min_x, min_y = 1e9, 1e9
    max_x, max_y = -1e9, -1e9
    for stroke in strokes:
        for x, y in stroke:
            max_x = max(max_x, x)
            max_y = max(max_y, y)
            min_x = min(min_x, x)
            min_y = min(min_y, y)

    justified: List[Stroke] = []
    for stroke in strokes:
        shifted: Stroke = []
        for x, y in stroke:
            shifted.append((x - min_x, y - min_y))
        justified.append(shifted)
    return justified


def max_extent(strokes: Sequence[Stroke]) -> Tuple[float, float]:
    max_x, max_y = 0.0, 0.0
    for stroke in strokes:
        for x, y in stroke:
            max_x = max(max_x, x)
            max_y = max(max_y, y)
    return max_x, max_y


def _angle(x1: float, y1: float, x2: float, y2: float) -> int:
    dx = x2 - x1
    dy = y2 - y1
    theta = math.atan2(dy, dx) + math.pi
    ang = round(theta / (math.pi / 8))
    return 0 if ang == 16 else ang


def _dice(strokes: Sequence[Stroke]) -> List[Line]:
    lines: List[Line] = []
    for stroke in strokes:
        if not stroke:
            continue
        p = stroke[0]
        for q in stroke[1:]:
            lines.append((p[0], p[1], q[0], q[1]))
            lines.append((q[0], q[1], p[0], p[1]))
            p = q
        lines.append((p[0], p[1], stroke[0][0], stroke[0][1]))
        lines.append((stroke[0][0], stroke[0][1], p[0], p[1]))
    return lines


def optimize(strokes: Sequence[Stroke], border: Tuple[float, float]) -> List[Line]:
    """Dice strokes into individual lines and sort by angle."""
    lines = _dice(strokes)
    output: List[Line] = []

    def emit_training_line(angle_bucket: int) -> None:
        cx, cy = 0.25, 0.25
        theta = angle_bucket * math.pi / 8
        x = math.cos(theta)
        y = math.sin(theta)
        x1, y1 = 0.25 * x - border[0] - cx, 0.25 * y - border[1] - cy
        x2, y2 = 0.05 * x - border[0] - cx, 0.05 * y - border[1] - cy
        output.append((x1, y1, x2, y2))

    for ang in range(0, 16):
        bucket = [line for line in lines if _angle(*line) == ang]
        if not bucket:
            continue
        bucket.sort(key=lambda item: (item[1], item[0]))
        emit_training_line(ang)
        output.extend(bucket)

    return output