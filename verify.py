"""Check the reported XML size differences from the supplied tables."""
import csv
from pathlib import Path


def read(name):
    with (Path(__file__).resolve().parent / "data" / name).open(newline="") as source:
        return list(csv.DictReader(source))


def require(condition, message):
    if not condition:
        raise ValueError(message)


archives = read("enwik9.csv")
sizes = {row["method"]: int(row["archive_bytes"]) for row in archives}
require(all(row["historical_roundtrip_exact"] == "True" for row in archives), "Historical integrity flag")
enwik9_sha256 = "159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc"
require({row["input_sha256"] for row in archives} == {enwik9_sha256}, "Unexpected enwik9 input digest")
require(len(sizes) == len(archives), "Duplicate enwik9 method")
require(all(int(row["input_bytes"]) == 1_000_000_000 for row in archives), "Unexpected input size")
require(sizes["raw_xz9e"] - sizes["sem_xz9e"] == 2_184_108, "F018 XZ gain")
require(sizes["plain_bz2"] - sizes["sem_bz2"] == 3_355_853, "R013D bzip2 gain")
require(sizes["tag_bz2"] - sizes["sem_bz2"] == 2_407_075, "R013D incremental gain")
require(sizes["raw_brotli11"] - sizes["sem_brotli11"] == 2_827_363, "F014 Brotli gain")
components = {(r["experiment"], r["method"]): int(r["archive_bytes"]) for r in read("components.csv")}
for experiment, backend, expected in [("R015A","lzma9",30_328), ("R015B","brotli11",33_350),
                                      ("R015B","zstd19",63_103), ("R016C","cm6m",74_887)]:
    gain = components[experiment, "plain_"+backend] - components[experiment, "sem_"+backend]
    require(gain == expected, f"{experiment} {backend} gain")
transfer = read("transfer.csv")
iso = [r for r in transfer if r["family"].startswith("iso-codes")]
mime = [r for r in transfer if r["family"].startswith("shared-mime-info")]
require(len(iso) == 7 and len(mime) == 1, "Transfer corpus membership")
require(all(r["byte_exact"] == "True" for r in transfer), "Transfer integrity flag")
require(all(int(r["f018_bytes"]) - int(r["two_channel_xz_bytes"]) == 192 for r in transfer), "Unused streams")
require(all(int(r["raw_xz_bytes"]) < int(r["two_channel_xz_bytes"]) for r in iso), "ISO ranking")
require(sum(int(r["f018_bytes"]) - int(r["raw_xz_bytes"]) for r in iso) == 3_464, "ISO total")
require(int(mime[0]["raw_xz_bytes"]) - int(mime[0]["f018_bytes"]) == 27_240, "MIME saving")
sector = read("sector_controls.csv")
inputs = read("sector_inputs.csv")
individual = [r for r in sector if r["family"] != "peppol_batch"]
batch = [r for r in sector if r["family"] == "peppol_batch"]
require(len(individual) == len(inputs) == 12 and len(batch) == 1, "Additional input counts")
require({r["sha256"] for r in individual} == {r["xml_sha256"] for r in inputs}, "Additional input hashes")
require(all(r["byte_exact"] == "True" and int(r["raw_xz_bytes"]) < int(r["six_xz_bytes"]) for r in sector),
        "Archive integrity and additional XZ ranking")
require(int(batch[0]["common_directory_bytes"]) == 327, "Batch directory accounting")
print("Verified enwik9, eight transfer records, two wiki snippets and ten billing files including their batch.")
