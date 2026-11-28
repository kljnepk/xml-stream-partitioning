# Reporting a replication

A useful replication includes the version or commit, Python and compressor versions, the public input or a reproducible generator, and complete output sizes. Verify the decoder against the original input. Identify the XML source, exact input SHA-256, presence of the four named elements, and whether files were compressed independently or as a batch. Compare direct compression, two streams, and six streams with the same backend and settings. Include every stream and header. Separate encode and decode timing.

For a proposed code change, run the commands in the root README and describe any change to the format or benchmark. Include a minimal fixture you have permission to redistribute.
