
from research_pipeline.scan.callgraph import build_source_callgraph
from research_pipeline.verify.caller_facts import function_key
from research_pipeline.verify.public_entry import (CALLER_NOT_FOUND, CONFIRMED_PUBLIC, NOT_REPRODUCED,
                                                    check_public_entry)

SOURCE = '''
def _mean(values):
    return sum(values) / len(values)

def _middle(items):
    return _mean(items)

def average(data):
    return _middle(data)

def direct(values):
    return 10 // len(values)

def literal_caller():
    return _mean([1, 2])

def lonely(values):
    return 10 // len(values)

def _orphan(values):
    return 10 // len(values)

def make(n):
    return _mean([0] * n)

class Box:
    def size(self, values):
        return 1 // len(values)
'''


def _check(function, arguments, exception="ZeroDivisionError", levels=2, source=SOURCE):
    graph = build_source_callgraph(source, "m.py")
    return check_public_entry(graph, function_key(graph, "m.py", function), source, arguments, exception,
                              max_levels=levels)


def test_a_public_target_is_called_directly_with_the_counterexample_inputs():
    record = _check("direct", {"values": []})
    assert record["status"] == CONFIRMED_PUBLIC
    assert record["call"] == "direct([])"


def test_the_public_caller_two_levels_up_is_found_and_reproduced():
    record = _check("_mean", {"values": []})
    assert record["status"] == CONFIRMED_PUBLIC
    assert record["call"] == "average([])"
    assert record["path"] == ["average", "_middle", "_mean"]


def test_levels_limit_how_far_the_search_goes():
    deep = ("def _c(v):\n    return 1 // len(v)\n\ndef _b(v):\n    return _c(v)\n\ndef _a(v):\n    return _b(v)\n\n"
            "def top(v):\n    return _a(v)\n")
    assert _check("_c", {"v": []}, levels=3, source=deep)["status"] == CONFIRMED_PUBLIC
    record = _check("_c", {"v": []}, levels=2, source=deep)
    assert record["status"] == NOT_REPRODUCED
    assert "no public function" in record["reason"]


def test_no_caller_at_all_is_its_own_status_and_never_latent():
    record = _check("_orphan", {"values": []})
    assert record["status"] == CALLER_NOT_FOUND
    assert "latent" not in str(record).lower()


def test_a_caller_that_passes_a_different_literal_is_not_confirmed():
    # literal_caller always passes [1, 2]; the witness [] cannot be passed by it. That is not a proof either way.
    record = _check("_mean", {"values": []}, levels=1)
    assert record["status"] != CONFIRMED_PUBLIC


def test_an_argument_that_is_an_expression_cannot_be_mapped():
    # make() passes [0] * n and literal_caller() passes [1, 2]: neither can be mapped to the counterexample.
    record = _check("_mean", {"values": []}, levels=1)
    assert record["status"] == NOT_REPRODUCED
    assert "expression" in record["reason"]


def test_an_input_the_replay_could_not_record_is_not_reproduced():
    record = _check("_mean", {"values": "<non-scalar; not captured>"})
    assert record["status"] == NOT_REPRODUCED
    assert "could not record" in record["reason"]


def test_a_call_that_does_not_raise_the_same_error_is_not_reproduced():
    record = _check("direct", {"values": [1]})
    assert record["status"] == NOT_REPRODUCED


def test_a_public_method_target_is_not_reproduced_and_says_why():
    record = _check("Box.size", {"self": "<non-scalar; not captured>", "values": []})
    assert record["status"] == NOT_REPRODUCED
    assert record["call"] == ""


def test_the_record_always_says_the_esbmc_caller_check_was_not_done():
    record = _check("direct", {"values": []})
    assert record["esbmc_caller_check"] is False and record["checked"] is True


def test_source_that_the_host_may_not_run_is_not_reproduced():
    source = "import os\n\ndef direct(values):\n    os.system('true')\n    return 10 // len(values)\n"
    record = _check("direct", {"values": []}, source=source)
    assert record["status"] == NOT_REPRODUCED
    assert "host" in record["reason"]
