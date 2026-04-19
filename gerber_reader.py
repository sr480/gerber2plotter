"""Helpers for extracting cut paths from Gerber files using pygerber."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import math
from typing import Iterable, List, Sequence, Tuple

from pygerber.gerberx3.api.v2 import GerberFile, FileTypeEnum, OnParserErrorEnum
from pygerber.gerberx3.parser2.command_buffer2 import ReadonlyCommandBuffer2
from pygerber.gerberx3.parser2.commands2.arc2 import Arc2
from pygerber.gerberx3.parser2.commands2.line2 import Line2
from pygerber.gerberx3.parser2.commands2.region2 import Region2
from pygerber.gerberx3.parser2.commands2.command2 import Command2
from pygerber.gerberx3.parser2.commands2.flash2 import Flash2
from pygerber.gerberx3.parser2.apertures2.circle2 import Circle2, NoCircle2
from pygerber.gerberx3.parser2.apertures2.rectangle2 import Rectangle2
from pygerber.gerberx3.parser2.apertures2.obround2 import Obround2
from pygerber.gerberx3.parser2.apertures2.polygon2 import Polygon2

MM_TO_INCH = 1.0 / 25.4

Point = Tuple[float, float]
Stroke = List[Point]


@dataclass
class GerberCutOptions:
    """Configuration for extracting cut paths."""

    arc_segments: int = 32


def _decimal_to_float(value: Decimal) -> float:
    return float(value)


def _vector_to_point(vector) -> Point:
    return (
        _decimal_to_float(vector.x.as_millimeters()) * MM_TO_INCH,
        _decimal_to_float(vector.y.as_millimeters()) * MM_TO_INCH,
    )


def _approximate_arc(command: Arc2, segments: int) -> Stroke:
    """Approximate an arc with line segments."""
    if segments < 4:
        segments = 4

    start = command.start_point
    end = command.end_point
    center = command.center_point

    start_vec = start - center
    end_vec = end - center
    radius = float(start_vec.length().as_millimeters()) * MM_TO_INCH

    # Compute angles in radians.
    start_angle = math.atan2(
        float(start_vec.y.as_millimeters()),
        float(start_vec.x.as_millimeters()),
    )
    end_angle = math.atan2(
        float(end_vec.y.as_millimeters()),
        float(end_vec.x.as_millimeters()),
    )

    # Determine direction based on command class (CW vs CCW)
    clockwise = command.__class__.__name__ != "CCArc2"

    if clockwise:
        if end_angle >= start_angle:
            end_angle -= 2 * math.pi
        step = (end_angle - start_angle) / segments
    else:
        if end_angle <= start_angle:
            end_angle += 2 * math.pi
        step = (end_angle - start_angle) / segments

    points: Stroke = []
    for i in range(segments + 1):
        angle = start_angle + step * i
        x = _decimal_to_float(center.x.as_millimeters()) * MM_TO_INCH + radius * math.cos(angle)
        y = _decimal_to_float(center.y.as_millimeters()) * MM_TO_INCH + radius * math.sin(angle)
        points.append((x, y))
    return points


def _extract_from_buffer(
    command_buffer: ReadonlyCommandBuffer2,
    options: GerberCutOptions,
) -> List[Stroke]:
    strokes: List[Stroke] = []

    def handle_command(command: Command2) -> None:
        if isinstance(command, Line2):
            start = _vector_to_point(command.start_point)
            end = _vector_to_point(command.end_point)
            strokes.append([start, end])
        elif isinstance(command, Arc2):
            strokes.append(_approximate_arc(command, options.arc_segments))
        elif isinstance(command, Flash2):
            strokes.extend(_flash_to_paths(command, options.arc_segments))
        elif isinstance(command, Region2):
            for nested in command.command_buffer:
                handle_command(nested)

    for cmd in command_buffer:
        handle_command(cmd)

    return strokes


def _flash_to_paths(command: Flash2, segments: int) -> List[Stroke]:
    aperture = command.aperture
    center = _vector_to_point(command.flash_point)

    if isinstance(aperture, NoCircle2):
        return []

    if isinstance(aperture, Circle2):
        radius = float(aperture.diameter.as_millimeters()) * MM_TO_INCH / 2.0
        return [_circle_path(center, radius, segments)]

    if isinstance(aperture, Rectangle2):
        return [
            _rectangle_path(
                center,
                aperture.x_size.as_millimeters(),
                aperture.y_size.as_millimeters(),
            )
        ]

    if isinstance(aperture, Obround2):
        return [
            _rectangle_path(
                center,
                aperture.x_size.as_millimeters(),
                aperture.y_size.as_millimeters(),
            )
        ]

    if isinstance(aperture, Polygon2):
        radius = float(aperture.outer_diameter.as_millimeters()) * MM_TO_INCH / 2.0
        return [_regular_polygon(center, radius, aperture.number_vertices, float(aperture.rotation))]

    return []


def _circle_path(center: Point, radius: float, segments: int) -> Stroke:
    points: Stroke = []
    for i in range(segments + 1):
        angle = 2 * math.pi * (i / segments)
        x = center[0] + radius * math.cos(angle)
        y = center[1] + radius * math.sin(angle)
        points.append((x, y))
    return points


def _rectangle_path(center: Point, width_mm: Decimal, height_mm: Decimal) -> Stroke:
    width = float(width_mm) * MM_TO_INCH
    height = float(height_mm) * MM_TO_INCH
    half_w = width / 2.0
    half_h = height / 2.0
    cx, cy = center
    return [
        (cx - half_w, cy - half_h),
        (cx + half_w, cy - half_h),
        (cx + half_w, cy + half_h),
        (cx - half_w, cy + half_h),
        (cx - half_w, cy - half_h),
    ]


def _regular_polygon(center: Point, radius: float, vertices: int, rotation_deg: float) -> Stroke:
    if vertices < 3:
        return []
    points: Stroke = []
    rotation_rad = math.radians(rotation_deg)
    for i in range(vertices + 1):
        angle = rotation_rad + (2 * math.pi * i / vertices)
        x = center[0] + radius * math.cos(angle)
        y = center[1] + radius * math.sin(angle)
        points.append((x, y))
    return points


def extract_cut_paths(
    gerber_path: str,
    *,
    options: GerberCutOptions | None = None,
) -> List[Stroke]:
    """Parse a Gerber file and return strokes suitable for cutting."""
    options = options or GerberCutOptions()
    gerber_file = GerberFile.from_file(gerber_path, file_type=FileTypeEnum.INFER)
    parsed = gerber_file.parse(on_parser_error=OnParserErrorEnum.Warn)
    return _extract_from_buffer(parsed._command_buffer, options)
