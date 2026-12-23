import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import coletar_bugsinpy_completo as coleta  # noqa: E402

FIXED = "import os\n\n\ndef f(x):\n    return x + 1\n\n\nclass C:\n    def m(self):\n        return 2\n"
BUGGY = FIXED.replace("x + 1", "x")
PATCH = """diff --git a/pkg/a.py b/pkg/a.py
--- a/pkg/a.py
+++ b/pkg/a.py
@@ -2,7 +2,7 @@
 
 
 def f(x):
-    return x
+    return x + 1
 
 
 class C:
"""


def test_changed_lines_are_split_by_function_and_the_rest_is_kept_apart():
    assert coleta.changed_functions(BUGGY, [1, 3, 5, 10]) == ({"f": [5], "C.m": [10]}, [1])


def test_the_buggy_file_is_rebuilt_only_when_the_patch_applies():
    assert coleta.undo_patch(FIXED, PATCH, "pkg/a.py") == BUGGY
    assert coleta.undo_patch("def other():\n    pass\n", PATCH, "pkg/a.py") is None
    assert coleta.undo_patch(FIXED, PATCH, "pkg/b.py") is None


def test_every_changed_function_becomes_a_part_of_the_same_bug(monkeypatch):
    monkeypatch.setattr(coleta, "_raw", lambda _repo, commit, _path: FIXED if commit == "new" else None)
    record = {"project": "p", "bugsinpy_id": "1", "repo_url": "", "buggy_commit": "old", "fixed_commit": "new"}
    parts, refused = coleta.collect_bug(record, PATCH)
    assert refused is None and [(p["bug"], p["function"], p["origem_do_arquivo"]) for p in parts] == [
        ("bip_p_1", "f", "refeito_pelo_patch")]
