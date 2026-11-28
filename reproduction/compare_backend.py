"""Measure and round-trip the archived bzip2 or Brotli formats on one XML input."""
import argparse
import filecmp
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'reference'))


def compare_bzip2(source, size, work):
    from codec_bzip2 import pack_plain, pack_struct, unpack_plain, unpack_struct

    results = {}
    for name in ('plain', 'tag', 'sem'):
        archive = work / f'{name}.h13'
        output = work / f'{name}.out'
        if name == 'plain':
            pack_plain(source, 0, size, archive)
            unpack_plain(archive, output, size)
        else:
            scratch = work / name
            scratch.mkdir()
            pack_struct(source, 0, size, name, scratch, archive)
            unpack_struct(archive, output, name)
        if not filecmp.cmp(source, output, shallow=False):
            raise ValueError(f'{name} round-trip failed')
        results[name] = archive.stat().st_size
    return results


def compare_brotli(source, size, work, tool):
    from RUN_R013D import split_channels
    from encode_f014 import compress, envelope
    from decode_f014 import decode

    streams, sizes, digest, _ = split_channels(source, 0, size, 'sem', work)
    results = {}
    for number, label, locations, lengths in ((0, 'plain', [source], [size]), (3, 'sem', streams, sizes)):
        parts = []
        for index, path in enumerate(locations):
            target = work / f'{label}-{index}.br'
            compress(path, target, tool)
            parts.append(target)
        archive = work / f'{label}.h14'
        envelope(archive, number, lengths, parts, digest, size)
        decoding = work / f'restore-{label}'
        decoding.mkdir()
        output = work / f'{label}.out'
        decode(archive, output, decoding, tool)
        if not filecmp.cmp(source, output, shallow=False):
            raise ValueError(f'{label} round-trip failed')
        results[label] = archive.stat().st_size
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backend', choices=('bzip2','brotli'))
    parser.add_argument('source', type=Path)
    parser.add_argument('--brotli', default='brotli', help='Path or command for the Brotli CLI')
    args = parser.parse_args()
    size = args.source.stat().st_size
    if not 0 < size <= 1_000_000_000:
        parser.error('Expected 1 to 1,000,000,000 input bytes')
    with tempfile.TemporaryDirectory() as tmp:
        if args.backend == 'bzip2':
            result = compare_bzip2(args.source, size, Path(tmp))
        else:
            exe = shutil.which(args.brotli)
            if not exe:
                parser.error('Brotli CLI is required for this backend')
            result = compare_brotli(args.source, size, Path(tmp), exe)
    print(json.dumps({'source_bytes':size, 'backend':args.backend, 'archive_bytes':result, 'byte_exact':True}))
