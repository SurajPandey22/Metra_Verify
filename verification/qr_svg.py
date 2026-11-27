"""Pure-Python QR Code SVG generator (ISO/IEC 18004 Byte mode, ECC Level L)."""

from __future__ import annotations

import html

# Reed-Solomon GF(256) with primitive polynomial 0x11D
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _EXP[_i + 255] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
_LOG[0] = 0


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_generator(degree: int) -> list[int]:
    poly = [1]
    for i in range(degree):
        next_poly = [0] * (len(poly) + 1)
        root = _EXP[i]
        for j, coef in enumerate(poly):
            next_poly[j] ^= coef
            next_poly[j + 1] ^= _gf_mul(coef, root)
        poly = next_poly
    return poly


def _rs_remainder(data: list[int], ec_count: int) -> list[int]:
    gen = _rs_generator(ec_count)
    buf = list(data) + [0] * ec_count
    for i in range(len(data)):
        coef = buf[i]
        if coef != 0:
            for j in range(1, len(gen)):
                buf[i + j] ^= _gf_mul(gen[j], coef)
    return buf[len(data) :]


# Version specs for ECC-L: (version, total_data_codewords, ec_per_block, blocks_g1, data_g1, blocks_g2, data_g2, align_pos)
_VERSION_SPECS = [
    (1, 19, 7, 1, 19, 0, 0, []),
    (2, 34, 10, 1, 34, 0, 0, [6, 18]),
    (3, 55, 15, 1, 55, 0, 0, [6, 22]),
    (4, 80, 20, 1, 80, 0, 0, [6, 26]),
    (5, 108, 26, 1, 108, 0, 0, [6, 30]),
    (6, 136, 18, 2, 68, 0, 0, [6, 34]),
]


def _encode_bits(payload: bytes):
    for ver, total_dc, ec_len, b1, d1, b2, d2, align in _VERSION_SPECS:
        # 4-bit mode (0100) + 8-bit length + 8*N data + 4-bit terminator
        needed_bits = 4 + 8 + len(payload) * 8
        if needed_bits <= total_dc * 8:
            bits: list[int] = []

            def push(val: int, length: int):
                for shift in range(length - 1, -1, -1):
                    bits.append((val >> shift) & 1)

            push(0b0100, 4)
            push(len(payload), 8)
            for byte in payload:
                push(byte, 8)
            term = min(4, total_dc * 8 - len(bits))
            push(0, term)
            while len(bits) % 8 != 0:
                bits.append(0)
            pad_bytes = [0xEC, 0x11]
            idx = 0
            while len(bits) < total_dc * 8:
                push(pad_bytes[idx % 2], 8)
                idx += 1

            codewords = [
                sum(bits[i + b] << (7 - b) for b in range(8))
                for i in range(0, len(bits), 8)
            ]
            # Split into blocks
            blocks_data: list[list[int]] = []
            blocks_ec: list[list[int]] = []
            pos = 0
            for _ in range(b1):
                blk = codewords[pos : pos + d1]
                blocks_data.append(blk)
                blocks_ec.append(_rs_remainder(blk, ec_len))
                pos += d1
            for _ in range(b2):
                blk = codewords[pos : pos + d2]
                blocks_data.append(blk)
                blocks_ec.append(_rs_remainder(blk, ec_len))
                pos += d2

            interleaved: list[int] = []
            max_d = max(len(b) for b in blocks_data)
            for i in range(max_d):
                for blk in blocks_data:
                    if i < len(blk):
                        interleaved.append(blk[i])
            for i in range(ec_len):
                for ec in blocks_ec:
                    interleaved.append(ec[i])

            out_bits: list[int] = []
            for cw in interleaved:
                for shift in range(7, -1, -1):
                    out_bits.append((cw >> shift) & 1)
            return ver, align, out_bits
    raise ValueError("QR payload too long for versions 1-6")


def _build_matrix(text: str) -> list[list[bool]]:
    payload = text.encode("utf-8")[:130]
    ver, align_coords, bit_stream = _encode_bits(payload)
    size = 17 + 4 * ver
    grid: list[list[int | None]] = [[None] * size for _ in range(size)]
    reserved: list[list[bool]] = [[False] * size for _ in range(size)]

    def set_mod(r: int, c: int, val: int, lock: bool = True):
        if 0 <= r < size and 0 <= c < size:
            grid[r][c] = val
            if lock:
                reserved[r][c] = True

    def place_finder(r0: int, c0: int):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = r0 + dr, c0 + dc
                if not (0 <= r < size and 0 <= c < size):
                    continue
                if dr in (-1, 7) or dc in (-1, 7):
                    set_mod(r, c, 0)
                elif dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                    set_mod(r, c, 1)
                else:
                    set_mod(r, c, 0)

    place_finder(0, 0)
    place_finder(0, size - 7)
    place_finder(size - 7, 0)

    # Alignment patterns
    for ar in align_coords:
        for ac in align_coords:
            if (ar == 6 and ac == 6) or (ar == 6 and ac == size - 7) or (ar == size - 7 and ac == 6):
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    val = 1 if (abs(dr) == 2 or abs(dc) == 2 or (dr == 0 and dc == 0)) else 0
                    set_mod(ar + dr, ac + dc, val)

    # Timing patterns
    for i in range(8, size - 8):
        bit = 1 if i % 2 == 0 else 0
        if not reserved[6][i]:
            set_mod(6, i, bit)
        if not reserved[i][6]:
            set_mod(i, 6, bit)

    # Dark module
    set_mod(size - 8, 8, 1)

    # Reserve format info areas
    for i in range(9):
        if i != 6:
            reserved[8][i] = True
            reserved[i][8] = True
    for i in range(size - 8, size):
        reserved[8][i] = True
        reserved[i][8] = True

    # Place data bits (mask 0: (r + c) % 2 == 0)
    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for r in rows:
            for c in (col, col - 1):
                if not reserved[r][c]:
                    b = bit_stream[bit_idx] if bit_idx < len(bit_stream) else 0
                    bit_idx += 1
                    if (r + c) % 2 == 0:
                        b ^= 1
                    grid[r][c] = b
        upward = not upward
        col -= 2

    # Format info for ECC-L (01) + Mask 0 (000) -> 5-bit data 01000
    # BCH(15,5) + mask 101010000010010 -> precomputed 15-bit format string for (L, mask 0) = 0b111011111000100
    fmt = 0b111011111000100
    fmt_bits = [(fmt >> i) & 1 for i in range(14, -1, -1)]
    # Top-left horizontal & vertical
    coords_h = [0, 1, 2, 3, 4, 5, 7, 8, size - 7, size - 6, size - 5, size - 4, size - 3, size - 2, size - 1]
    coords_v = [size - 1, size - 2, size - 3, size - 4, size - 5, size - 6, size - 7, 8, 7, 5, 4, 3, 2, 1, 0]
    for i, b in enumerate(fmt_bits):
        grid[8][coords_h[i]] = b
        grid[coords_v[i]][8] = b

    return [[bool(cell) for cell in row] for row in grid]


def render_qr_svg(text: str, size_px: int = 160, fg: str = "#0F172A", bg: str = "#FFFFFF") -> str:
    """Return an inline scannable SVG string for the given QR text payload."""
    matrix = _build_matrix(text)
    dim = len(matrix)
    quiet = 2
    total = dim + quiet * 2
    rects = []
    for r, row in enumerate(matrix):
        for c, dark in enumerate(row):
            if dark:
                rects.append(f'<rect x="{c + quiet}" y="{r + quiet}" width="1" height="1" fill="{fg}"/>')
    body = "".join(rects)
    escaped_title = html.escape(text)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total} {total}" '
        f'width="{size_px}" height="{size_px}" role="img" aria-label="QR Code for {escaped_title}" '
        f'shape-rendering="crispEdges">'
        f'<rect width="{total}" height="{total}" fill="{bg}"/>'
        f"{body}</svg>"
    )
