"""Draws app.ico (a blue shield with a white X) using only the standard library.   python make_icon.py"""
import math
import struct
import zlib

SIZES = (16, 24, 32, 48, 256)
BLUE, EDGE, WHITE = (31, 95, 174), (15, 55, 120), (255, 255, 255)


def shield_half_width(y):
    """Half the shield's width at height y (0 top .. 1 bottom), or None outside it."""
    if y < 0.07 or y > 0.95:
        return None
    if y < 0.52:
        return 0.40
    t = (y - 0.52) / 0.43
    return 0.40 * math.sqrt(max(0.0, 1 - t * t)) if t < 1 else None


def sample(x, y):
    """Colour (r, g, b) or None at a point in 0..1 x 0..1."""
    half = shield_half_width(y)
    if half is None or abs(x - 0.5) > half:
        return None
    inside_x = half - abs(x - 0.5)
    below = shield_half_width(y + 0.04)
    near_edge = inside_x < 0.035 or y < 0.105 or below is None or abs(x - 0.5) > below - 0.03
    # white X
    u, v = x - 0.5, y - 0.42
    if abs(u) < 0.2 and abs(v) < 0.2 and (abs(abs(u) - abs(v)) < 0.055):
        return WHITE
    return EDGE if near_edge else BLUE


def render(size, ss=4):
    rows = []
    for py in range(size):
        row = []
        for px in range(size):
            r = g = b = a = 0
            for sy in range(ss):
                for sx in range(ss):
                    c = sample((px + (sx + .5) / ss) / size, (py + (sy + .5) / ss) / size)
                    if c:
                        r, g, b, a = r + c[0], g + c[1], b + c[2], a + 1
            n = ss * ss
            row.append((r // a, g // a, b // a, 255 * a // n) if a else (0, 0, 0, 0))
        rows.append(row)
    return rows


def png(size, rows):
    raw = b''.join(b'\x00' + b''.join(bytes(p) for p in row) for row in rows)

    def chunk(kind, data):
        body = kind + data
        return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


def dib(size, rows):
    pixels = b''
    for row in reversed(rows):
        pixels += b''.join(bytes((b, g, r, a)) for (r, g, b, a) in row)
    mask_row = b'\x00' * (((size + 31) // 32) * 4)
    header = struct.pack('<IiiHHIIiiII', 40, size, size * 2, 1, 32, 0, len(pixels) + len(mask_row) * size, 0, 0, 0, 0)
    return header + pixels + mask_row * size


def main():
    images = []
    for size in SIZES:
        rows = render(size)
        images.append((size, png(size, rows) if size >= 256 else dib(size, rows)))
    out = struct.pack('<HHH', 0, 1, len(images))
    offset = 6 + 16 * len(images)
    body = b''
    for size, data in images:
        out += struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32, len(data), offset + len(body))
        body += data
    open('app.ico', 'wb').write(out + body)
    print('wrote app.ico', len(out + body), 'bytes')


if __name__ == '__main__':
    main()
