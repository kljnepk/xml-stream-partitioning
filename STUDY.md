# Reversible XML Stream Partitioning Before General-Purpose Compression

Piotr Wyszyński · Technical note

A fixed lexical preprocessor reduced the complete archives of the one-billion-byte English Wikipedia benchmark by **3,355,853 bytes with bzip2, 2,827,363 with Brotli and 2,184,108 with XZ**. The same preprocessor increased the combined size of seven XML code tables. A simpler two-stream control explains the gain on a separate MIME database. The results identify which workloads merit an additional preprocessing step.

![Complete enwik9 savings with three backends and XZ size changes on external XML files](figures/xml-transfer.png)

## What changed inside the archive?

The baseline applies XZ preset 9 with extreme mode to the original bytes. The candidate uses the same preset on each of six streams. A byte-level parser routes data after the opening names `title`, `id`, `timestamp` and `text` into four dedicated streams. Two more streams carry other bytes and tag bytes. The decoder follows the same state transitions while consuming the streams and reconstructs the byte sequence, including markup and whitespace. The 144-byte header records the input digest and stream lengths. This is a lexical transformation and can process an incomplete XML fragment.

### One corpus, three compression methods

| Backend on enwik9 | Direct | Six channels | Saving |
| --- | ---: | ---: | ---: |
| XZ 9 extreme | 211,776,220 B | 209,592,112 B | 2,184,108 B |
| bzip2 level 9 | 253,977,891 B | 250,622,038 B | 3,355,853 B |
| Brotli 11, window 22 | 235,258,622 B | 232,431,259 B | 2,827,363 B |

The archived full runs report byte-exact recovery. Each pair uses the same input and backend. The Brotli comparison counts a 64-byte wrapper for direct coding and a 144-byte wrapper for six channels. Direct bzip2 and XZ have no additional project wrapper. With bzip2, separating tags alone produced 253,029,113 B. The four named content channels removed another 2,407,075 B relative to that control. The bzip2 log records 28.49 s for direct decoding and 803.27 s for six-channel decoding on the original iMac. Those are single-run timings of the tested implementations. Software distribution sizes are outside these archive totals. [Measurements](data/enwik9.csv)

### Transfer to two other XML formats

Each file was compressed separately. The settings and inputs were fixed before the new size measurements. A second, exploratory comparison retained only the tag/plain split and used an 80-byte two-stream header.

| Input | Direct XZ | Six channels | Two channels |
| --- | ---: | ---: | ---: |
| iso-codes 4.18.0, seven nonempty canonical XML tables | 149,784 B | 153,248 B | 151,904 B |
| shared-mime-info 2.4, freedesktop.org.xml | 230,872 B | 203,632 B | 203,440 B |

Direct XZ produced the smallest archive on each ISO table. On the MIME database, separating markup saved 27,432 B for the two-channel variant. All eight files used only the tag and other-data streams in the six-channel format. Each paid 192 B for four unused streams and their directory entries. All three methods recovered every input byte in this extension. File sizes and corpus structure vary together, so these observations cannot identify a general size threshold. [Per-file measurements and input hashes](data/transfer.csv)

### Wiki snippets and electronic billing examples

Two short MediaWiki test fixtures from Gensim and all ten XML examples under the pinned Peppol Billing rules were replayed with the same six-stream and two-stream profiles. Each method reproduced the inputs exactly. In these tests direct XZ beat both splitters on both wiki fixtures and on all ten individual billing documents. The Bulgarian fixture expanded by 10.84% and the English table-markup fixture by 1.04% with six streams versus direct XZ. Small wiki fixtures and the historical enwik9 corpus differ in size and content.

| Peppol examples | Direct XZ | Six-stream XZ | Two-stream XZ | Direct Zstandard-19 |
| --- | ---: | ---: | ---: | ---: |
| Sum of ten separately stored files | 17,556 B | 21,328 B | 19,408 B | 17,089 B |
| One batch of the same ten files, including directory | 4,383 B | 4,831 B | 4,639 B | 4,377 B |

Batching gave a much larger benefit here than selecting between the compression profiles. The common 327-byte directory preserves filenames and file lengths in the batch. The separately encoded totals cover ten file payloads. These small specification examples do not model the volumes or diversity of a billing service. The reference implementation uses a fixed set of tag names. [All runs and SHA-256 digests](data/sector_controls.csv) · [Input paths and revisions](data/sector_inputs.csv)

## Where this fits

XMill established that grouping structurally related XML data can improve conventional compression. This study measures a fixed, small lexical rule, its complete representation cost and the benefit beyond a simpler split. XMill was a prior-art reference in this study. There is no matched-size result for XMill in these tables. [Liefke and Suciu, SIGMOD 2000](https://www.en.pms.ifi.lmu.de/publications/projektarbeiten/Felix.Weigel/xmlindex/material/liefke00xmill.pdf)

On two 16 MiB windows, the same split saved 30,328 B with LZMA-9, 33,350 B with Brotli-11 and 63,103 B with Zstandard-19. These are two windows of the same corpus. The project also tested the preprocessor with its own C++ context model. On two previously studied 4 MiB windows, CM6M fell from 3,022,706 B to 2,947,819 B, a saving of 74,887 B. Plain Brotli-11 used 2,242,285 B on the same windows. These small-window numbers have a different denominator from the full enwik9 study. [Component comparisons](data/components.csv)

## Reproduce the measurements

With Python 3.10 or newer, run from this directory. The first command verifies the arithmetic in the supplied tables and requires no dataset or dependencies. The other commands create complete archives, restore them and check the bytes on a small example. The Brotli run requires the external Brotli CLI. Use version 1.2.0 for the archived corpus comparison.

```sh
python3 verify.py
python3 reproduction/replay.py examples/entries.xml
python3 reproduction/compare_backend.py bzip2 examples/entries.xml
python3 reproduction/compare_backend.py brotli examples/entries.xml
```

For the eight-file extension, obtain the versions and filenames in the transfer table. Verify each input SHA-256 first. Run the command on those files in table order. For the original XZ pair, supply the exact enwik9 file (1,000,000,000 B, SHA-256 `159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc`). The runner uses temporary disk-backed streams. Allow several GiB of temporary space and substantially more time and memory than for the small examples. The in-memory two-channel demonstration runs on inputs up to 10 MB. The other two full-corpus comparisons use the same commands with enwik9 as the argument. The package includes the historical bzip2, Brotli and XZ encoding and decoding routines. The size tables for smaller-window component comparisons are archived measurements. [Debian iso-codes](https://packages.debian.org/trixie/iso-codes) · [Debian shared-mime-info](https://packages.debian.org/trixie/shared-mime-info) · [enwik9 and benchmark context](https://mattmahoney.net/dc/text.html)

To repeat the full run, set `corpus` to the unpacked input file. Check its SHA-256 against the digest above before comparing archive sizes. The commands below compress and decode that input with each backend.

```sh
corpus=/path/to/enwik9
python3 reproduction/replay.py "$corpus"
python3 reproduction/compare_backend.py bzip2 "$corpus"
python3 reproduction/compare_backend.py brotli "$corpus"
```

The full enwik9 figures come from original iMac runs covering all three backends. End-to-end reference paths were subsequently exercised on small inputs. The later check repeated the two-path self-test, five malformed-header checks, and the eight-file transfer experiment. The benchmark counts complete archives. Encoder and decoder distribution sizes are outside the measurement.

For the additional XML fixtures, point the script at checkouts of Gensim 4.3.3 and Peppol BIS Billing 3 at commit `38d693d71d28d813781323a6ca97324edcc4d239`. Set up the Python 3.12 virtual environment from the [README](README.md#try-it) for the pinned python-zstandard 0.25.0 dependency (libzstd 1.5.7 in the recorded runs). Each XZ path uses preset 9 extreme. Direct Zstandard uses levels 3 and 19, one frame per input.

```sh
.venv/bin/python reproduction/compare_sector_xml.py /path/to/gensim /path/to/peppol-bis-invoice-3
```

[Measurement provenance, source versions and dataset credits](PROVENANCE.md)
