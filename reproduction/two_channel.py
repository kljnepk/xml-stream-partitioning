"""Two-stream lexical XML baseline on small files. Each archive carries its own sizes and digest."""
import hashlib
import lzma
import struct


HEADER = struct.Struct("<4sBBBBQ32s")
LENGTHS = struct.Struct("<QQ")
PRESET = 9 | lzma.PRESET_EXTREME


def encode(data):
    channels = (bytearray(), bytearray())
    inside = False
    for value in data:
        channels[int(inside)].append(value)
        if inside:
            inside = value != 62
        else:
            inside = value == 60
    packed = [lzma.compress(channel, preset=PRESET) for channel in channels]
    header = HEADER.pack(b"T2XZ", 1, 1, 3, 2, len(data), hashlib.sha256(data).digest())
    directory = b"".join(LENGTHS.pack(len(raw), len(enc)) for raw, enc in zip(channels, packed))
    return header + directory + b"".join(packed)


def decode(archive):
    magic, version, mode, backend, count, length, sha = HEADER.unpack_from(archive)
    if (magic, version, mode, backend, count) != (b"T2XZ", 1, 1, 3, 2):
        raise ValueError("invalid format")
    start = HEADER.size + count * LENGTHS.size
    buffers = []
    for index in range(count):
        raw_size, compressed_size = LENGTHS.unpack_from(archive, HEADER.size + index * LENGTHS.size)
        data = lzma.decompress(archive[start:start + compressed_size])
        if len(data) != raw_size:
            raise ValueError("channel size mismatch")
        buffers.append(data)
        start += compressed_size
    if start != len(archive) or sum(map(len, buffers)) != length:
        raise ValueError("archive size mismatch")
    offsets = [0, 0]
    inside = False
    output = bytearray()
    for _ in range(length):
        index = int(inside)
        value = buffers[index][offsets[index]]
        output.append(value)
        offsets[index] += 1
        if inside:
            inside = value != 62
        else:
            inside = value == 60
    if offsets != list(map(len, buffers)) or hashlib.sha256(output).digest() != sha:
        raise ValueError("decoded data mismatch")
    return output
