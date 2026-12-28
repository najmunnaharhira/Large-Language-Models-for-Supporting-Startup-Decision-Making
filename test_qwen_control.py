import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import derive_qwen_control as q
from compare_qwen_probes import verify


class TokenChecks(unittest.TestCase):
    def test_only_type_changes_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"source", Path(tmp)/"derived"
            original = b"head" + q.NORMAL + b"tensors"
            expected = b"head" + q.CONTROL + b"tensors"
            src.write_bytes(original)
            with patch.multiple(q, OFFSET=4, SOURCE=hashlib.sha256(original).hexdigest(),
                                CANDIDATE=hashlib.sha256(expected).hexdigest()):
                q.derive(src, dst)
                self.assertEqual(dst.read_bytes(), expected)
                for target in (dst, src):
                    with self.assertRaises(FileExistsError):
                        q.derive(src, target)
                self.assertEqual(src.read_bytes(), original)

    def test_unknown_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            src, dst = Path(tmp)/"unknown", Path(tmp)/"target"
            src.write_bytes(b"GGUF")
            with self.assertRaisesRegex(ValueError, "snapshot"):
                q.derive(src, dst)
            self.assertFalse(dst.exists())

    def test_warning_and_behavior(self):
        data = dict(node="v24.11.1", backend={"release":"v1.0.0"}, context=4096,
                    options=dict(temperature=0, seed=42, maxTokens=1400),
                    flags=[[128247, True, True], [151643, True, True],
                           [151644, True, False], [151645, True, True]],
                    boundaries=[[[522, 82, 29], [128247]]], tokenHash="a"*64,
                    probes=[[a, "OK", "eogToken", {}] for a in
                            ("baseline", "evidence-only", "structured")],
                    maxInput=307, withTarget=0, eos=151645)
        source = dict(data, snapshot=q.SOURCE, warnings=["control-looking token: 128247 fixture"])
        fixed = dict(data, snapshot=q.CANDIDATE, warnings=[])
        self.assertEqual(verify(source, fixed)["spare"], 2389)
        for change in (dict(tokenHash="b"*64), dict(warnings=["new warning"]),
                       dict(eos=128247), dict(probes=[]), dict(snapshot=q.SOURCE)):
            with self.assertRaises(ValueError):
                verify(source, dict(fixed, **change))
        with self.assertRaises(ValueError):
            verify(dict(source, warnings=[]), fixed)
