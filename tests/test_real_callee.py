from research_pipeline.verify.grounding import ground
from research_pipeline.verify.hypothesis import BugHypothesis
from research_pipeline.verify.real_callee import RealCalleeCheck, stub_dependence

SOURCE = '''
import json

def fetch(client, arn):
    reply = client.get_secret_value(SecretId=arn)
    size = len(reply)
    return 10 // size

def plain(items):
    return 10 // len(items)

def direct(client):
    return 10 // client.count()
'''


def _grounded(function, expression, line):
    h = BugHypothesis(file="m.py", function=function, suspect_expression=expression, line=line)
    grounded = ground(h, SOURCE)
    assert not hasattr(grounded, "reason"), grounded
    return grounded


def test_a_value_derived_from_a_stubbed_call_is_reported_with_the_call():
    grounded = _grounded("fetch", "10 // size", 7)
    assert stub_dependence(SOURCE, grounded) == ("client.get_secret_value",)


def test_a_value_taken_from_a_parameter_depends_on_no_stub():
    grounded = _grounded("plain", "10 // len(items)", 10)
    assert stub_dependence(SOURCE, grounded) == ()


def test_a_stubbed_call_inside_the_suspect_expression_counts():
    grounded = _grounded("direct", "10 // client.count()", 13)
    assert stub_dependence(SOURCE, grounded) == ("client.count",)


def test_the_record_says_what_was_checked_and_what_was_not():
    record = RealCalleeCheck(checked=True, stub_dependent=("client.count",)).to_dict()
    assert record["checked"] is True
    assert record["stub_dependent"] == ["client.count"]
    assert record["method"] == "static"
    assert record["real_rerun"] is False


WRITER = '''
class Writer:
    def __init__(self, client, name):
        self._client = client
        self._name = name
        self._buffer = []

    def flush(self):
        response = self._client.batch_write_item(RequestItems={self._name: self._buffer})
        unprocessed = response['UnprocessedItems']
        return unprocessed

    def size(self):
        return 10 // len(self._buffer)
'''


def _writer(function, expression, line):
    h = BugHypothesis(file="m.py", function=function, suspect_expression=expression, line=line)
    grounded = ground(h, WRITER)
    assert not hasattr(grounded, "reason"), grounded
    return grounded


def test_a_method_of_an_object_the_harness_invents_for_a_self_attribute_counts_as_a_stub():
    # boto3 BatchWriter._flush (17/12/2026): the KeyError came from the client the harness invented for self._client.
    grounded = _writer("Writer.flush", "response['UnprocessedItems']", 10)
    assert stub_dependence(WRITER, grounded) == ("self._client.batch_write_item",)


def test_a_plain_self_attribute_depends_on_no_stub():
    grounded = _writer("Writer.size", "10 // len(self._buffer)", 14)
    assert stub_dependence(WRITER, grounded) == ()
