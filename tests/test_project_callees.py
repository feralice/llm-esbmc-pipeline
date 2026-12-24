"""Real code of project functions instead of stubs (verify/project_callees.py)."""
import ast

import pytest

from research_pipeline.verify.project_callees import inline_project_callees, project_folder

TARGET = "from pkg.utils import helper\n\n\ndef target(x):\n    return helper(x)\n"


def _project(tmp_path, **files):
    for name, text in files.items():
        path = tmp_path / (name.replace("__", "/") + ".py")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    return tmp_path


def _run(source, x):
    space = {}
    exec(compile(source, "m", "exec"), space)  # noqa: S102 - code written in this test
    return space["target"](x)


def test_helper_comes_with_what_it_needs_and_lines_keep_their_numbers(tmp_path):
    root = _project(tmp_path, pkg__utils="import re\nWORD = 'b'\n\ndef inner(x):\n    return re.sub('a', WORD, x)\n\n"
                                         "def helper(x):\n    return inner(x) + '!'\n")
    source, brought = inline_project_callees(TARGET, root)
    assert brought == ("helper",)
    assert source.splitlines()[3:5] == TARGET.splitlines()[3:5]
    assert _run(source, "aa") == "bb!"


def test_other_names_of_the_same_import_stay(tmp_path):
    root = _project(tmp_path, pkg__utils="def helper(x):\n    return x\n\nclass Other:\n    pass\n")
    source, brought = inline_project_callees(TARGET.replace("import helper", "import (helper,\n    Other)"), root)
    assert brought == ("helper",)
    assert ast.unparse(ast.parse(source).body[0]) == "from pkg.utils import Other"


@pytest.mark.parametrize("utils", [
    "@cache\ndef helper(x):\n    return x\n",
    "async def helper(x):\n    return x\n",
    "def helper(x):\n    yield x\n",
    "def helper(x):\n    return requests.get(x)\n",
    "import requests\ndef helper(x):\n    return requests.get(x)\n",
    "def helper(x):\n    global seen\n    seen = x\n",
    "try:\n    from fast import helper\nexcept ImportError:\n    def helper(x):\n        return x\n",
    "def helper(x):\n    return x\n\nhelper = wrap(helper)\n",
    "STATE = make()\ndef helper(x):\n    return STATE\n",
    "def helper(x):\n" + "    x += 1\n" * 50 + "    return x\n",
])
def test_a_helper_that_may_behave_differently_stays_an_import(tmp_path, utils):
    assert inline_project_callees(TARGET, _project(tmp_path, pkg__utils=utils)) == (TARGET, ())


def test_two_files_under_the_same_module_name_are_ambiguous(tmp_path):
    root = _project(tmp_path, a__pkg__utils="def helper(x):\n    return 1\n", b__pkg__utils="def helper(x):\n    return 2\n")
    assert inline_project_callees(TARGET, root) == (TARGET, ())


@pytest.mark.parametrize("extra", ["START = helper(1)\n", "@helper\ndef other():\n    pass\n", "helper = None\n",
                                   "def inner():\n    return 'mine'\n"])
def test_a_name_needed_at_load_or_already_bound_stays_an_import(tmp_path, extra):
    root = _project(tmp_path, pkg__utils="def inner(x):\n    return x\n\ndef helper(x):\n    return inner(x)\n")
    assert inline_project_callees(TARGET + extra, root) == (TARGET + extra, ())


def test_project_folder_of_a_dataset_file(tmp_path):
    (tmp_path / "bug_1").mkdir()
    assert project_folder(tmp_path, "x/bug_1__p2.py") == tmp_path / "bug_1"
    assert project_folder(tmp_path, "x/other.py") == tmp_path
