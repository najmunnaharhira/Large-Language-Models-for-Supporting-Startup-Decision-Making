"""Create a separate, pinned GGUF candidate for tokenizer validation."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

SOURCE = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
CANDIDATE = "406ef000efa9ac8e34cee98aac6af00fcbd0c0287288642c034b7501d416bf8d"
# Offset of tokenizer.ggml.token_type[128247] in this exact GGUF v3 only.
OFFSET = 3102070
NORMAL = struct.pack("<i", 1)
CONTROL = struct.pack("<i", 3)


def digest(stream):
    stream.seek(0)
    return hashlib.file_digest(stream, "sha256").hexdigest()


def derive(source, target):
    with source.open("rb") as original:
        if digest(original) != SOURCE:
            raise ValueError("Unexpected source snapshot")
        original.seek(OFFSET)
        if original.read(4) != NORMAL:
            raise ValueError("Unexpected token type")
        original.seek(0)
        with target.open("xb") as output:
            prefix = original.read(OFFSET)
            if len(prefix) != OFFSET or original.read(4) != NORMAL:
                raise ValueError("Source changed")
            output.write(prefix)
            output.write(CONTROL)
            while block := original.read(4 << 20):
                output.write(block)
        original.seek(0)
        with target.open("rb") as candidate:
            if candidate.read(OFFSET) != original.read(OFFSET):
                raise ValueError("Prefix differs")
            if candidate.read(4) != CONTROL or original.read(4) != NORMAL:
                raise ValueError("Incorrect type change")
            while block := original.read(4 << 20):
                if candidate.read(len(block)) != block:
                    raise ValueError("Unexpected model differences")
            if candidate.read(1) or digest(original) != SOURCE:
                raise ValueError("Snapshot changed")
            if digest(candidate) != CANDIDATE:
                raise ValueError("Unexpected derivative digest")
            return dict(source=SOURCE, candidate=CANDIDATE, token=128247,
                        offset=OFFSET, changed_bytes=1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    print(json.dumps(derive(**vars(parser.parse_args())), indent=2))
