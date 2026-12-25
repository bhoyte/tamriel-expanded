"""Raised timber ridge, staggered gables and carved end profiles in local metres."""

import math as m


def details(b, box, spire, roof):
    n, w, d, h = b["num"], b["w"], b["d"], b["eaves"]

    def ridge(x, y, z, length, span, rise, along_y=False):
        a = m.pi / 2 if along_y else 0

        def p(u, v):
            return x + u * m.cos(a) - v * m.sin(a), y + u * m.sin(a) + v * m.cos(a)

        for end in [-1, 1]:
            for i in range(7):
                t = i / 6
                X, Y = p(end * (length / 2 - 1 + 4 * t), 0)
                box(
                    X,
                    Y,
                    z + rise - 0.48 + t * t * 3,
                    0.79,
                    0.74,
                    1.25,
                    "Gold" if i % 2 == 0 else "Timber",
                    a,
                )
            for side in [-1, 1]:
                for i in range(13):
                    t = i / 12
                    X, Y = p(end * (length / 2 + 0.1), side * span / 2 * t)
                    box(X, Y, z + rise * (1 - t) - 0.28, 0.69, span / 22, 1, "Gold", a)
        for side in [-1, 1]:
            X, Y = p(0, side * span * 0.49)
            box(X, Y, z - 0.4, length + 0.5, 0.64, 0.64, "Timber", a)
            for j in range(15):
                X, Y = p((j / 14 - 0.5) * length * 0.95, side * span * 0.49)
                box(X, Y, 0, 0.64, 0.7, z + 0.07, "Timber", a)
                box(X, Y, z - 0.7, 0.8, 0.85, 0.5, "Gold", a)

    if n == 26:
        box(0, 0, 0, w * 0.51, d, h, "Timber")
        box(0, 0, 0, w, d * 0.70, h * 0.52, "Stone")
        for side in [-1, 1]:
            x = side * w * 0.355
            box(x, 0, h * 0.5, 12, d * 0.72, 3.5, "Plaster")
            roof(x, 0, h * 0.5 + 3.5, 14, d * 0.73, 7, "Slate")
            for y in [-0.33, 0.33]:
                spire(x, d * y, 0, 6.3, 5.7, 16, "Stone")
                spire(x, d * y, 15, 6.5, 6.5, 3.2, "Timber")
                spire(x, d * y, 18, 7, 0.25, 12, "Slate")
                spire(x, d * y, 29, 0.65, 0.12, 3, "Gold")
        roof(0, 0, h, w * 0.54, d, 15, "Roof")
        ridge(0, 0, h, d, w * 0.54, 15, True)
        box(0, d * 0.14, h, 39, 17, 8, "Timber")
        roof(0, d * 0.14, h + 8, 44, 19, 10, "Gold")
        ridge(0, d * 0.14, h + 8, 44, 19, 10)
        for y, z, span in [(-41, 7, 14), (-38, 12, 21), (-34, 17, 25)]:
            roof(0, y + 5, z, span, 12, span * 0.45, "Roof")
            for side in (-1, 1):
                box(side * span * 0.4, y, 0, 0.83, 0.85, z + 1, "Ashlar")
        box(0, -d / 2 - 0.02, 0, 6, 1.2, 7, "Glass")
        for x in [-3.2, 3.2]:
            box(x, -d / 2 - 0.22, 0, 0.64, 1.4, 8, "Gold")
    if n == 18:
        # A curved, ribbed shell tapers at both ends beneath the inverted keel.
        for j in range(27):
            t = j / 26 - 0.5
            width = d * (1 - 2.25 * t * t)
            x = t * (w - 2)
            box(x, 0, 0, 2.08, width, h, "Timber" if j % 2 == 0 else "Plaster")
            for side in [-1, 1]:
                box(x, side * width * 0.49, h - 1, 0.58, 1, 1.6, "Gold")
                if j % 3 == 0:
                    box(x, side * width * 0.49, 0, 0.64, 1.2, h, "Timber")
                    for k in range(6):
                        f = k / 6
                        box(
                            x,
                            side * width * (1 - f) * 0.5,
                            h + (b["ridge"] - h) * f,
                            0.53,
                            1.3,
                            1.25,
                            "Timber",
                        )
            box(x, 0, b["ridge"] - 0.2 + (t * t) * 15, 2.12, 0.95, 0.87, "Gold")
        roof(0, 0, h, w + 0.65, d + 0.65, b["ridge"] - h, "Roof", True)
        roof(0, -d * 0.33, 5, 10, 11, 4, "Slate")
        for x in [-4, 4]:
            box(x, -d * 0.48, 0, 0.6, 0.6, 6, "Timber")
    if n == 19:
        # Stepped stone wings and a raised open hearth on the high shoulder.
        for sign in [-1, 1]:
            for j in range(9):
                box(sign * (j + 0.5) * w / 19, 4.3 - j * 0.24, 0, 1.12, 1.4, 7 - j * 0.59, "Stone")
                box(
                    sign * (j + 0.5) * w / 19, 4.2 - j * 0.24, 6.65 - j * 0.59, 1.24, 1.5, 0.42, "Ashlar"
                )
        spire(0, 4.6, 5, 1.8, 0.77, 4, "Ashlar", 7)
        spire(0, -2.8, 0, 2.8, 2.5, 1.5, "Stone")
        spire(0, -2.8, 1.5, 2.3, 2.1, 0.38, "Clay")
        spire(0, -2.8, 1.89, 1.52, 1.35, 0.13, "Gold")
