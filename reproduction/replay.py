"""Apply the archived F018 implementation to one input and measure both complete files."""
import argparse
import contextlib
import csv
import filecmp
import sys
import tempfile
from pathlib import Path


def compare(source):
    from RUN_R013D import split_channels
    from run_f018 import package_sem, xz_compress_file
    from decode_f018 import decode_raw, decode_sem

    size = source.stat().st_size
    if not 0 < size <= 1_000_000_000:
        raise ValueError("F018 expects a nonempty file of at most 1,000,000,000 bytes")
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        with contextlib.redirect_stdout(sys.stderr):
            plain = work / "raw.xz"
            xz_compress_file(source, plain)
            paths, _, digest, _ = split_channels(source, 0, size, "sem", work)
            packed = []
            for channel, path in enumerate(paths):
                target = work / f"channel-{channel}.xz"
                xz_compress_file(path, target)
                packed.append(target)
            sem = work / "sem.h18x"
            package_sem(sem, digest, size, paths, packed)
            decode_dir = work / "decode"
            decode_dir.mkdir()
            decode_sem(sem, work / "from-sem", decode_dir)
            decode_raw(plain, work / "from-raw", size, digest)
            for name in ("from-raw", "from-sem"):
                if not filecmp.cmp(source, work / name, shallow=False):
                    raise ValueError("round-trip mismatch")
        result = {"file": source.name, "sha256": digest, "input_bytes": size,
                "raw_xz_bytes": plain.stat().st_size, "f018_bytes": sem.stat().st_size,
                "byte_exact": True}
        if size <= 10_000_000:
            from two_channel import encode, decode
            data = source.read_bytes()
            archive = encode(data)
            if decode(archive) != data:
                raise ValueError("two-channel round-trip mismatch")
            result["two_channel_xz_bytes"] = len(archive)
        else:
            result["two_channel_xz_bytes"] = ""
        return result


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--sources", type=Path, default=Path(__file__).resolve().parent / "reference",
                      help="Directory with the archived RUN_R013D.py, run_f018.py and decode_f018.py")
    args.add_argument("inputs", nargs="+", type=Path)
    options = args.parse_args()
    sys.path.insert(0, str(options.sources.resolve()))
    rows = [compare(path) for path in options.inputs]
    if rows:
        writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
