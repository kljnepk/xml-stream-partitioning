"""Replay the two wiki snippets and ten e-invoicing specification examples on pinned inputs."""
import argparse
import bz2
import csv
import hashlib
import json
import struct
import sys
import tempfile
from pathlib import Path

import zstandard as zstd
from replay import compare

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "reference"))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def measure(family, filename, raw, work, index=b""):
    path = work / filename
    path.write_bytes(raw)
    result = compare(path)
    row = dict(family=family, file=filename, sha256=digest(raw), input_bytes=len(raw),
               common_directory_bytes=len(index), raw_xz_bytes=result["raw_xz_bytes"] + len(index),
               six_xz_bytes=result["f018_bytes"] + len(index),
               two_xz_bytes=result["two_channel_xz_bytes"] + len(index))
    for level in (3, 19):
        stream = zstd.ZstdCompressor(level=level, threads=0, write_checksum=False,
                                     write_content_size=True).compress(raw)
        if zstd.ZstdDecompressor().decompress(stream) != raw:
            raise ValueError("Zstandard round-trip mismatch")
        row[f"raw_zstd{level}_bytes"] = len(index) + len(stream)
    return dict(**row, byte_exact=result["byte_exact"])


def indexed_batch(items):
    directory = json.dumps([(name, len(data)) for name, data in items],
                           ensure_ascii=True, separators=(",", ":")).encode("ascii")
    prefix = struct.pack(">I", len(directory)) + directory
    body = b"".join(data for _, data in items)
    directory_length, = struct.unpack(">I", prefix[:4])
    restored = []
    offset = 0
    for name, length in json.loads(prefix[4:4 + directory_length]):
        restored.append((name, body[offset:offset + length]))
        offset += length
    if restored != items or offset != len(body):
        raise ValueError("batch directory mismatch")
    return prefix, body


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gensim", type=Path, help="Gensim 4.3.3 repository root")
    parser.add_argument("peppol", type=Path, help="Pinned Peppol BIS Billing 3 repository root")
    args = parser.parse_args()
    roots = {"mediawiki": args.gensim, "peppol": args.peppol}
    with (HERE.parent / "data/sector_inputs.csv").open(newline="") as source:
        inputs = list(csv.DictReader(source))
    rows, billing_files = [], []
    with tempfile.TemporaryDirectory() as folder:
        for rec in inputs:
            family, name = rec["family"], rec["file"]
            data = (roots[family] / rec["repository_path"]).read_bytes()
            raw = bz2.decompress(data) if family == "mediawiki" else data
            if digest(raw) != rec["xml_sha256"]:
                raise ValueError(f"XML input mismatch for {name}")
            rows.append(measure(family, name, raw, Path(folder)))
            if family == "peppol":
                billing_files.append((name, raw))
        prefix, body = indexed_batch(sorted(billing_files))
        rows.append(measure("peppol_batch", "peppol-batch.bin", body, Path(folder), prefix))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
