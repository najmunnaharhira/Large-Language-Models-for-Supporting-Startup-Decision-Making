"""Compare private, independently generated Qwen tokenizer probe reports."""
import json
import sys
from pathlib import Path

from derive_qwen_control import CANDIDATE, SOURCE


def verify(before, after):
    if before["snapshot"] != SOURCE or after["snapshot"] != CANDIDATE:
        raise ValueError("Incorrect model files")
    warnings = before["warnings"]
    if len(warnings) != 1 or "control-looking token: 128247 " not in warnings[0]:
        raise ValueError("Source warning did not reproduce")
    if after["warnings"] != []:
        raise ValueError("Candidate emitted diagnostics")
    for field in ("node", "backend", "options", "probes", "context", "eos",
                  "flags", "boundaries", "tokenHash", "maxInput", "withTarget"):
        if before[field] != after[field]:
            raise ValueError(f"Probe difference in {field}")
    if (after["node"] != "v24.11.1" or after["backend"]["release"] != "v1.0.0"
            or after["context"] != 4096 or after["options"] !=
            {"temperature": 0, "seed": 42, "maxTokens": 1400}):
        raise ValueError("Runtime mismatch")
    if (after["eos"] != 151645 or after["withTarget"] != 0
            or after["flags"] != [[128247, True, True], [151643, True, True],
                                  [151644, True, False], [151645, True, True]]
            or after["boundaries"][0] != [[522, 82, 29], [128247]]):
        raise ValueError("Review special token behavior")
    if ([p[:3] for p in after["probes"]] !=
            [[arm, "OK", "eogToken"] for arm in ("baseline", "evidence-only", "structured")]):
        raise ValueError("Dummy generation failed")
    spare = 4096 - 1400 - after["maxInput"]
    if spare <= 0 or after["maxInput"] <= 0:
        raise ValueError("Context budget")
    return dict(snapshot=CANDIDATE, warnings=0, dummy_pairs=3, spare=spare)


if __name__ == "__main__":
    print(json.dumps(verify(*(json.loads(Path(p).read_bytes()) for p in sys.argv[1:]))))
