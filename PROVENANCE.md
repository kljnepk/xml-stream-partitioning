# Measurements and source materials

The one-billion-byte XML figures are transcribed from the R013D, F014 and F018 experiment records. The archived encoders and decoders produced the same input hash. The shorter-window comparisons come from R015A, R015B and R016C. Selected original routines are in reproduction/reference. The small-file replay, the explicit two-channel control and the figure were prepared for this note.

The transfer set consists of all seven nonempty canonical XML files in the iso-codes 4.18.0 XML directory and the XML database distributed with shared-mime-info 2.4. Symlink aliases and an empty ISO file were excluded. The file `data/transfer.csv` pins each input digest. The second comparison was added after examining the six-channel results. File lengths include independently compressed streams and container headers. Reported single-run decoding times belong to the original bzip2 experiment.

The enwik9 text is derived from an English Wikipedia dump distributed for a compression benchmark. The XML test inputs originate with the iso-codes and shared-mime-info contributors. Obtain these inputs under the terms of their respective distributions. Python's standard library supplies the lzma and bz2 bindings to the underlying compression libraries. The supplied materials consist of project code, measurements and illustrations. [Benchmark data and attribution](https://mattmahoney.net/dc/text.html) · [iso-codes](https://packages.debian.org/trixie/iso-codes) · [shared-mime-info](https://packages.debian.org/trixie/shared-mime-info)

| Experiment record (original archive hash) | SHA-256 |
| --- | --- |
| R013D, full-corpus bzip2 and tag-only control | `9724b5ed0675515a079fa70b2e8d7a0262214dde8977c8cc13efa417cb0f9923` |
| F018, full-corpus XZ | `9566d3e35811594aa96f196b20caf8c237a4c5c3f1e84e539ec58a6a31fb1dca` |
| R016C, context-model windows | `2dffddac0938d7ee42b9b1a2e16b9263ceb72cd57916981963e0ef1beab1b666` |
| F014, full-corpus Brotli | `218a5b33f7a8faabfaa600d7ce43def7b8f116dd237ebef7de64978fb67b9022` |
| R015A, LZMA windows | `0855149c1f266b69dbc6d8b27d89a41fe93bca96998c57614285a2df35abfeed` |
| R015B, Zstandard and Brotli windows | `f362b96f0b6b800abe510fcb26510b175f7a3b453af2631c71082ce2be655021` |

The additional market-oriented check used the two sub-1-MB compressed wiki fixtures in the Gensim 4.3.3 test data directory with “wiki” in their filenames and all ten direct XML children of the Peppol Billing rules examples directory. The largest compressed Gensim wiki fixture is outside this sample. Fixture selection, separate-file coding and a shared-directory batch are specified in the runner. Only measurements, checksums and reproduction code are included. [Gensim test fixtures](https://github.com/piskvorky/gensim/tree/4.3.3/gensim/test/test_data) · [Peppol specification examples](https://github.com/OpenPEPPOL/peppol-bis-invoice-3/tree/38d693d71d28d813781323a6ca97324edcc4d239/rules/examples)

The XML research records are credited to Piotr Wyszyński. The English note and replay tools accompany the original measurements. The verification scripts and figure document the archived measurements. Obtain the source datasets from the providers listed above.

The README figure is generated from the versioned CSV files. To regenerate it with Matplotlib installed, run `python3 figures/plot.py` from the repository root. [Figure source](figures/plot.py)
