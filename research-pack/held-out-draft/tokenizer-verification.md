# Qwen tokenizer verification before freeze

The original Qwen2.5-1.5B Instruct GGUF v3 declares token 128247 (`</s>`) as normal. The CPU loader warned and promoted it to control on load. The [llama.cpp vocabulary implementation](https://github.com/ggml-org/llama.cpp/blob/master/src/llama-vocab.cpp) provides context for this heuristic. The observations here come from the installed runtime. They apply only to these exact files.

| Artifact | SHA-256 |
| --- | --- |
| Source | `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e` |
| Separate candidate | `406ef000efa9ac8e34cee98aac6af00fcbd0c0287288642c034b7501d416bf8d` |

The metadata array `tokenizer.ggml.token_type` contains 151936 signed 32-bit values. Entry 128247 starts at byte 3102070 in the pinned source. Changing type 1 to 3 changes one byte. The utility checks the source digest before using the offset, requires a new destination, verifies every other byte and checks the expected output digest. Keep failed or incomplete copies out of the study. Preserve the original. The candidate needs separate approval, a new freeze and matching collector configuration.

## Local dry run

Node v24.11.1, node-llama-cpp and Windows x64 binding 3.22.4, reported backend release v1.0.0, CPU, Qwen template, fresh 4096-token contexts, temperature 0, seed 42 and 1400 generated tokens per answer. The original produced one control-token warning and the derivative produced zero. Both treated 128247 as special and end-of-generation. The declared EOS remained 151645. Ordinary literal text `</s>` encoded as [522, 82, 29] and special parsing produced [128247] on both.

All 351 rendered draft inputs produced identical token sequences across the two files. None contained 128247. The maximum length was 307, leaving 2389 positions beyond the response allowance. Each of three dummy requests per file returned OK with an end-of-generation stop. The check compared token counts as well. No study input was used for generation. These checks establish agreement on tested inputs only. They cannot establish identical behavior on future outputs, especially if a model emits a literal delimiter.

## Replay privately

Place `check_qwen_control.mjs` next to the locked runtime's node_modules directory. Use the exact private preview array containing text and its UTF-8 SHA-256 per request. Keep previews, reports and models outside Git. From the repository root, substitute private paths and capture stdout separately from diagnostics.

```sh
python -B derive_qwen_control.py SOURCE.gguf NEW.gguf
node PRIVATE/check_qwen_control.mjs SOURCE.gguf PRIVATE/prompt-preview.json > PRIVATE/original.probe.json
node PRIVATE/check_qwen_control.mjs NEW.gguf PRIVATE/prompt-preview.json > PRIVATE/corrected.probe.json
python -B compare_qwen_probes.py PRIVATE/original.probe.json PRIVATE/corrected.probe.json
```

Use a shell with UTF-8 redirection. Stop on nonzero exit, unexpected warnings, drift or disagreement. Match the preview to the eventual frozen prompts and repeat before collection. The offline unit suite tests file handling and report comparison with fixtures. It does not load a model.
