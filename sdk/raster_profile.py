"""Bounded static raster-header profile; no decoding, metadata extraction or IO.

This author checklist checks container framing and declared primary dimensions,
not full image integrity, decoder safety, file provenance, or publication.
"""
from __future__ import annotations

from zlib import crc32
from studio.pipeline import MAX_FILE

RASTER_EXTENSIONS = {"png", "jpg", "webp"}
MAX_AXIS = 4096
MAX_PIXELS = 4_194_304
MAX_PACKAGE_PIXELS = 8_388_608
MAX_STEPS = 65_536  # bounded chunk/marker traversal, including JPEG byte stuffing

_MESSAGES = {
    "image-format": "Signature, en-tête ou structure de conteneur hors profil raster.",
    "image-dimensions": "Dimensions hors profil : axes de 1 à 4096 et au plus 4 194 304 pixels par image.",
    "image-budget": "Budget dépassé : au plus 8 388 608 pixels raster par paquet.",
    "image-animation": "Image animée hors profil raster statique.",
    "image-complexity": "Trop de blocs ou marqueurs pour le profil raster limité.",
}


class RasterError(ValueError):
    def __init__(self, code):
        self.code = code
        super().__init__(_MESSAGES[code])


def require(condition, code="image-format"):
    if not condition:
        raise RasterError(code)


def dimension(width, height):
    require(1 <= width <= MAX_AXIS and 1 <= height <= MAX_AXIS
            and width * height <= MAX_PIXELS, "image-dimensions")
    return width, height


def uint(data, start, length, endian="big"):
    require(start >= 0 and length > 0 and start + length <= len(data))
    return int.from_bytes(data[start:start + length], endian)


def png(data):
    require(data.startswith(b"\x89PNG\r\n\x1a\n"))
    pos, count, size, idat_bytes = 8, 0, None, 0
    idat_seen, idat_finished = False, False
    while pos < len(data):
        count += 1
        require(count <= MAX_STEPS, "image-complexity")
        length = uint(data, pos, 4)
        end = pos + 12 + length
        require(end <= len(data))
        kind = data[pos + 4:pos + 8]
        require(len(kind) == 4 and all(65 <= b <= 90 or 97 <= b <= 122 for b in kind))
        body = pos + 8
        # CRC checks only chunk framing, never decompresses any payload.
        require(crc32(data[pos + 4:body + length]) & 0xFFFFFFFF == uint(data, body + length, 4))
        if count == 1:
            require(kind == b"IHDR" and length == 13)
            size = dimension(uint(data, body, 4), uint(data, body + 4, 4))
            bit_depth, color, compression, filtering, interlace = data[body + 8:body + 13]
            depths = {0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8}, 4: {8, 16}, 6: {8, 16}}
            require(bit_depth in depths.get(color, ()) and compression == filtering == 0 and interlace in (0, 1))
        else:
            require(kind != b"IHDR")
            if kind in {b"acTL", b"fcTL", b"fdAT"}:
                raise RasterError("image-animation")
            if kind == b"IDAT":
                require(not idat_finished)
                idat_seen = True
                idat_bytes += length
            elif kind == b"IEND":
                require(length == 0 and end == len(data) and idat_bytes > 0 and size is not None)
                return size
            else:
                if idat_seen:
                    idat_finished = True
                # Reject unknown critical chunks; ancillary contents are not interpreted.
                require(97 <= kind[0] <= 122 or kind == b"PLTE")
        pos = end
    raise RasterError("image-format")


# Baseline, extended sequential and progressive 8-bit primary frames only.
_JPEG_SOF = {0xC0, 0xC1, 0xC2}
_JPEG_FRAME_MARKERS = set(range(0xC0, 0xD0)) - {0xC4, 0xC8, 0xCC}


def jpeg(data):
    require(data.startswith(b"\xff\xd8"))
    pos, count, size, components, scans = 2, 0, None, set(), 0
    in_scan = False
    while pos < len(data):
        count += 1
        require(count <= MAX_STEPS, "image-complexity")
        if in_scan:
            # Skip entropy-coded bytes without decoding them. FF00 is stuffing;
            # restart markers belong to a scan. Other markers end this scan.
            pos = data.find(b"\xff", pos)
            require(pos >= 0)
        else:
            require(data[pos] == 0xFF)
        while pos < len(data) and data[pos] == 0xFF:
            pos += 1
        require(pos < len(data))
        marker = data[pos]
        pos += 1
        if in_scan and (marker == 0 or 0xD0 <= marker <= 0xD7):
            continue
        in_scan = False
        if marker == 0xD9:
            require(size is not None and scans > 0 and pos == len(data))
            return size
        # No repeated SOI, stray restart/stuffing, temporary or DNL marker.
        require(marker not in {0, 1, 0xD8, 0xDC} and not 0xD0 <= marker <= 0xD7)
        length = uint(data, pos, 2)
        require(length >= 2 and pos + length <= len(data))
        body = pos + 2
        payload = length - 2
        if marker in _JPEG_FRAME_MARKERS:
            require(marker in _JPEG_SOF and size is None and scans == 0 and payload >= 6)
            require(data[body] == 8)
            n = data[body + 5]
            require(n in (1, 3, 4) and payload == 6 + 3 * n)
            components = {data[body + 6 + 3 * i] for i in range(n)}
            require(len(components) == n)
            size = dimension(uint(data, body + 3, 2), uint(data, body + 1, 2))
        elif marker == 0xDA:
            require(size is not None and payload >= 4)
            n = data[body]
            require(1 <= n <= len(components) and payload == 4 + 2 * n)
            used = {data[body + 1 + 2 * i] for i in range(n)}
            require(len(used) == n and used <= components)
            scans += 1
            in_scan = True
        else:
            # Permit only common tables, restart interval, APP and comment
            # segments; their content is neither decoded nor exported.
            require(marker in {0xC4, 0xDB, 0xDD, 0xFE} or 0xE0 <= marker <= 0xEF)
        pos += length
    raise RasterError("image-format")


def webp(data):
    require(len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
            and uint(data, 4, 4, "little") == len(data) - 8)
    pos, count, canvas, image = 12, 0, None, None
    while pos < len(data):
        count += 1
        require(count <= MAX_STEPS, "image-complexity")
        require(pos + 8 <= len(data))
        kind, length = data[pos:pos + 4], uint(data, pos + 4, 4, "little")
        body = pos + 8
        end = body + length
        padded = end + (length & 1)
        require(padded <= len(data) and (end == padded or data[end] == 0))
        if kind in {b"ANIM", b"ANMF"}:
            raise RasterError("image-animation")
        if kind == b"VP8X":
            require(count == 1 and length == 10 and canvas is None)
            flags = data[body]
            require(not flags & 2, "image-animation")
            require(not flags & 0xC1 and data[body + 1:body + 4] == b"\x00\x00\x00")
            canvas = dimension(uint(data, body + 4, 3, "little") + 1,
                               uint(data, body + 7, 3, "little") + 1)
        elif kind == b"VP8 ":
            require(image is None and length >= 10 and not data[body] & 1
                    and data[body + 3:body + 6] == b"\x9d\x01\x2a")
            image = dimension(uint(data, body + 6, 2, "little") & 0x3FFF,
                              uint(data, body + 8, 2, "little") & 0x3FFF)
        elif kind == b"VP8L":
            require(image is None and length >= 5 and data[body] == 0x2F)
            bits = uint(data, body + 1, 4, "little")
            require(bits >> 29 == 0)
            image = dimension((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1)
        else:
            # Extended static WebP may contain metadata/alpha, but unknown
            # simple layouts are out of this intentionally strict profile.
            require(canvas is not None and kind in {b"ICCP", b"ALPH", b"EXIF", b"XMP "})
        pos = padded
    require(image is not None and (canvas == image if canvas is not None else count == 1))
    return image


def inspect(extension, content):
    """Return bounded primary width/height for bytes in the file's declared format."""
    parsers = {"png": png, "jpg": jpeg, "webp": webp}
    require(extension in parsers and isinstance(content, bytes) and 0 < len(content) <= MAX_FILE)
    return parsers[extension](content)
