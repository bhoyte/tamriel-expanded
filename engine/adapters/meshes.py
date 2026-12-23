"""Read model shapes from the player's own Skyrim archives, for checks only.

Nothing is written. Never commit, export or ship what this returns.
"""

from __future__ import annotations

import mmap
import struct
from pathlib import Path

import numpy as np

SHAPES = {"BSTriShape", "BSLODTriShape", "BSMeshLODTriShape", "BSSubIndexTriShape"}


def lz4_block(src, out):
    """Append one LZ4 block to `out`."""
    i, n = 0, len(src)
    while i < n:
        token = src[i]
        i += 1
        size = token >> 4
        if size == 15:
            while True:
                size += src[i]
                i += 1
                if src[i - 1] != 255:
                    break
        out += src[i : i + size]
        i += size
        if i >= n:
            break
        back = src[i] | src[i + 1] << 8
        i += 2
        size = token & 15
        if size == 15:
            while True:
                size += src[i]
                i += 1
                if src[i - 1] != 255:
                    break
        size += 4
        start = len(out) - back
        if back == 0 or start < 0:
            raise ValueError("Bad LZ4 offset")
        if back >= size:
            out += out[start : start + size]
        else:
            piece = bytes(out[start:])
            out += (piece * (size // back + 1))[:size]


def lz4_frame(src, size):
    if src[:4] != b"\x04\x22\x4d\x18":
        raise ValueError("Not an LZ4 frame")
    flags = src[4]
    i = 7 + 8 * bool(flags & 8) + 4 * bool(flags & 1)
    out = bytearray()
    while True:
        n = struct.unpack_from("<I", src, i)[0]
        i += 4
        if n == 0:
            break
        body = src[i : i + (n & 0x7FFFFFFF)]
        i += (n & 0x7FFFFFFF) + 4 * bool(flags & 16)
        if n >> 31:
            out += body
        else:
            lz4_block(body, out)
    if len(out) != size:
        raise ValueError("LZ4 size mismatch")
    return bytes(out)


class Archive:
    def __init__(self, path):
        self.file = Path(path).open("rb")
        self.buf = b = mmap.mmap(self.file.fileno(), 0, access=mmap.ACCESS_READ)
        magic, version, at, self.flags, folders, files, _, names, _ = struct.unpack_from("<4s8I", b)
        if magic != b"BSA\0" or version != 105:
            raise ValueError("Not a Special Edition archive")
        counts = [struct.unpack_from("<QIIQ", b, at + 24 * k)[1] for k in range(folders)]
        p = at + 24 * folders
        rows = []
        for n in counts:
            size = b[p]
            folder = b[p + 1 : p + size].decode("cp1252")
            p += 1 + size
            for _ in range(n):
                rows.append((folder, *struct.unpack_from("<QII", b, p)[1:]))
                p += 16
        titles = b[p : p + names].split(b"\0")
        self.index = {
            f"{folder}\\{t.decode('cp1252')}".lower(): (size, offset)
            for (folder, size, offset), t in zip(rows, titles)
        }
        if len(rows) != files:
            raise ValueError("Archive index mismatch")

    def read(self, name):
        size, p = self.index[name]
        packed = bool(self.flags & 4) != bool(size & 0x40000000)
        size &= 0x3FFFFFFF
        if self.flags & 0x100:
            skip = 1 + self.buf[p]
            p, size = p + skip, size - skip
        raw = self.buf[p : p + size]
        return lz4_frame(raw[4:], struct.unpack_from("<I", raw)[0]) if packed else raw


def triangles(nif):
    """Every visible triangle in a model, in its own units: (n, 3, 3)."""
    p = nif.index(b"\n") + 1
    version, _, user, blocks, stream = struct.unpack_from("<IBIII", nif, p)
    if (version, stream) != (0x14020007, 100):
        raise ValueError(f"Unsupported model {version:x}/{stream}")
    p += 17
    for _ in range(3):
        p += 1 + nif[p]
    kinds = []
    n = struct.unpack_from("<H", nif, p)[0]
    p += 2
    for _ in range(n):
        size = struct.unpack_from("<I", nif, p)[0]
        kinds.append(nif[p + 4 : p + 4 + size].decode())
        p += 4 + size
    which = struct.unpack_from(f"<{blocks}H", nif, p)
    p += 2 * blocks
    sizes = struct.unpack_from(f"<{blocks}I", nif, p)
    p += 4 * blocks
    n = struct.unpack_from("<I", nif, p)[0]
    p += 8
    for _ in range(n):
        p += 4 + struct.unpack_from("<I", nif, p)[0]
    p += 4 + 4 * struct.unpack_from("<I", nif, p)[0]
    starts = np.cumsum([p, *sizes])
    local, children, shapes = {}, {}, {}
    for k in range(blocks):
        kind, q = kinds[which[k] & 0x7FFF], int(starts[k])
        node = kind.endswith("Node") and kind.startswith(("Ni", "BS"))
        if not node and kind not in SHAPES:
            continue
        q += 4
        q += 4 + 4 * struct.unpack_from("<I", nif, q)[0] + 4
        flags, *f = struct.unpack_from("<I13f", nif, q)
        q += 60
        if flags & 1:
            continue  # Hidden
        local[k] = np.array(f[3:12]).reshape(3, 3) * f[12], np.array(f[:3])
        if node:
            n = struct.unpack_from("<I", nif, q)[0]
            children[k] = struct.unpack_from(f"<{n}i", nif, q + 4)
            continue
        q += 28
        desc, faces, verts, data = struct.unpack_from("<QHHI", nif, q)
        q += 16
        if data:
            stride = (desc & 15) * 4
            v = np.ndarray((verts, 3), "<f4", nif, q, (stride, 4)).astype(float)
            t = np.frombuffer(nif, "<u2", 3 * faces, q + stride * verts).reshape(-1, 3)
            shapes[k] = v[t]
    out = []

    def walk(k, turn, move):
        if k not in local:
            return
        r, t = local[k]
        move, turn = turn @ t + move, turn @ r
        if k in shapes:
            out.append(shapes[k] @ turn.T + move)
        for c in children.get(k, ()):
            walk(c, turn, move)

    walk(0, np.eye(3), np.zeros(3))
    return np.concatenate(out) if out else np.empty((0, 3, 3))


def library(data):
    """Look a model up across the base game's mesh archives."""
    archives = [Archive(f) for f in sorted(Path(data).glob("Skyrim - Meshes*.bsa"))]
    cache = {}

    def load(model):
        key = "meshes\\" + model.lower().replace("/", "\\")
        if key not in cache:
            source = next((a for a in archives if key in a.index), None)
            cache[key] = None if source is None else triangles(source.read(key))
        return cache[key]

    return load
