"""
Graphtec cutter protocol implementation (Silhouette Cameo/Portrait).

Copied and modernized from gerber2graphtec/graphtec.py.
"""

import math
import sys


class Graphtec:
    def __init__(self, fd=None):
        self.fd = fd or sys.stdout
        self.scale = 2.54 * 200
        self.offset = (4.0, 0.5)
        self.matrix = (1, 0, 0, 1)
        self.media_size = (12, 11)
        self.blade_overlap = 0.001

    def emit(self, data: str) -> None:
        self.fd.write(data)

    def start(self) -> None:
        papertype = "100"
        trackenhancing = "0"
        orientation = "1"
        page = [
            "media_size",
            int(self.scale * self.media_size[0]),
            int(self.scale * self.media_size[1]),
        ]
        margintop = 500
        marginright = 320
        self.emit("\x1b\x04")
        self.emit("\x1b\x05")
        self.emit("TT\x03")
        self.emit("FG\x03")
        self.emit("FW" + papertype + "\x03")
        self.emit("FC18\x03")
        self.emit("FY" + trackenhancing + "\x03")
        self.emit("FN" + orientation + "\x03")
        self.emit("FE0\x03")
        self.emit("TB71\x03")
        self.emit("FA\x03")
        self.emit(
            "FU" + str(page[2] - margintop) + "," + str(page[1] - marginright) + "\x03"
        )
        self.emit("FM1\x03")
        self.emit("TB50,1\x03")
        self.emit("FO" + str(page[2] - margintop) + "\x03")
        self.emit("&100,100,100,\\0,0,")
        self.emit("Z" + str(page[1]) + "," + str(page[2]) + ",L0,")

    def end(self) -> None:
        self.emit("&1,1,1,TB50,0\x03")
        self.emit("FO0\x03")
        self.emit("H,")

    def transform(self, x: float, y: float) -> tuple[float, float]:
        tx = self.matrix[0] * x + self.matrix[1] * y + self.offset[0]
        ty = self.matrix[2] * x + self.matrix[3] * y + self.offset[1]
        tx = tx * self.scale
        ty = ty * self.scale
        return tx, ty

    def move(self, x: float, y: float) -> None:
        x, y = self.transform(x, y)
        self.emit("M%.3f,%.3f\x03" % (x, y))

    def draw(self, x: float, y: float) -> None:
        x, y = self.transform(x, y)
        self.emit("D%.3f,%.3f\x03" % (x, y))

    def closed_path(self, stroke: list[tuple[float, float]]) -> None:
        if len(stroke) < 3:
            return
        self.move(*stroke[0])
        for point in stroke[1:]:
            self.draw(*point)
        self.draw(*stroke[0])

    def path(self, stroke: list[tuple[float, float]]) -> None:
        self.move(*stroke[0])
        for point in stroke[1:]:
            self.draw(*point)

    def _comp(self, x1: float, y1: float, x2: float, y2: float) -> tuple[float, float, float, float]:
        dx = x2 - x1
        dy = y2 - y1
        theta = math.atan2(dy, dx)
        dist_pre = -self.blade_overlap
        dist_post = self.blade_overlap
        dx1 = dist_pre * math.cos(theta)
        dy1 = dist_pre * math.sin(theta)
        dx2 = dist_post * math.cos(theta)
        dy2 = dist_post * math.sin(theta)
        return dx1, dy1, dx2, dy2

    def line(self, x1: float, y1: float, x2: float, y2: float) -> None:
        dx1, dy1, dx2, dy2 = self._comp(x1, y1, x2, y2)
        self.move(x1 + dx1, y1 + dy1)
        self.draw(x2 + dx2, y2 + dy2)

    def set(self, **kwargs) -> None:
        for key, value in kwargs.items():
            if key == "speed":
                self.emit("!" + str(value) + "\x03")
            elif key == "force":
                self.emit("FX" + str(value) + ",0\x03")
            elif key == "offset":
                self.offset = value
            elif key == "matrix":
                self.matrix = value
            elif key == "media_size":
                self.media_size = value
            elif key == "blade_overlap":
                self.blade_overlap = value