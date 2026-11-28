# Reversible XML Stream Partitioning Before General-Purpose Compression

Piotr Wyszyński · Research software and technical note

[![Verify research results on main](https://github.com/kljnepk/xml-stream-partitioning/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/kljnepk/xml-stream-partitioning/actions/workflows/verify.yml)

On **enwik9**, the first 1,000,000,000 bytes of an English Wikipedia XML dump, a reversible six-stream preprocessor reduced the archive by **3,355,853 bytes with bzip2**, **2,827,363 with Brotli**, and **2,184,108 with XZ**. All three original runs reported recovery of the exact input bytes. This repository contains the reference encoders, decoders and recorded measurements. [Full technical note](STUDY.md)

![Archive savings on enwik9 with three backends and size changes on other XML inputs.](figures/xml-transfer.png)

| Complete archive on enwik9 | Direct | With six streams | Reduction |
| --- | ---: | ---: | ---: |
| bzip2-9 | 253,977,891 B | 250,622,038 B | 1.32% |
| Brotli-11 | 235,258,622 B | 232,431,259 B | 1.20% |
| XZ-9 extreme | 211,776,220 B | 209,592,112 B | 1.03% |

The transform separates markup and the contents associated with four fixed element names: `title`, `id`, `timestamp`, and `text`. Each row uses the same backend and settings on both sides. Archive sizes include the recorded framing. The historical Brotli comparison includes a 64-byte direct wrapper and a 144-byte six-stream wrapper. In the bzip2 run, the four named fields saved another **2,407,075 B** beyond separating markup alone. That run also took 803.27 s to decode the six-stream format versus 28.49 s for direct bzip2, one timing per method. [Byte counts and input hashes](data/enwik9.csv)

**Transfer to other XML.** On the MIME database, two streams already matched the gain of six within 192 B. Direct XZ was smaller on each of seven ISO code tables, both short wiki fixtures and all ten Peppol billing examples. The published results refer to specific layouts and data sizes. [ISO and MIME measurements](data/transfer.csv) · [Wiki and billing measurements](data/sector_controls.csv)

## Try it

From the repository root, use Python 3.12. The first two commands use Python's standard library. They check the result tables and reconstruct the supplied XML example with direct XZ, two streams, and six streams.

```sh
python3 verify.py
python3 reproduction/replay.py examples/entries.xml
```

The full small-input test suite uses the dependencies in `requirements.txt` and the Brotli command-line tool. On macOS with Homebrew, run `brew install brotli`. On Debian or Ubuntu, run `sudo apt-get install brotli`. The included GitHub Actions workflow runs the following check with these dependencies. The full-corpus, bzip2 and Brotli commands, original versions, data sources and input SHA-256 values are in the technical note. [Reproduction instructions](STUDY.md#reproduce-the-measurements) · [Experimental inputs](data/sector_inputs.csv)

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

## License and citation

Code in this repository is available under the [MIT license](LICENSE). Original prose, figures and the presentation of the measurement tables are available under [CC BY 4.0](LICENSES/CC-BY-4.0.txt). Third-party datasets and libraries retain their own terms. [Citation](CITATION.cff) · [Measurement provenance and credits](PROVENANCE.md) · [Reporting a replication](CONTRIBUTING.md)
