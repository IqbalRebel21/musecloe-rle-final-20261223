# Fastest Run-Length Encoder

[![make.fun bounty](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![make.fun rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/IqbalRebel21/musecloe-rle-final-20261223/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/IqbalRebel21/musecloe-rle-final-20261223/reward.svg)](https://make.fun/competitions/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

`main.py` reads the one input line from `/input/<id>.in` (1 to 900,000
lowercase letters) and writes its run-length encoding — each maximal run
as the letter followed by its decimal length, a run of one written with
count 1 — to `/output/<id>.out`.

The encoder is built only from C-speed whole-buffer operations, with no
per-run Python loop and no `re` import: one bigint xor marks every run
boundary, masking and deleting zero bytes yields the run letters,
splitting on boundary separators yields every run length in one
`bytes(map(len, pieces))` pass, and letters plus single-digit counts are
interleaved by strided slice assignment. Counts of 10 or more are written
as placeholder bytes first and expanded to decimal afterwards; runs
longer than 255 are expanded per occurrence with their true counts.
