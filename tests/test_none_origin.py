"""Idea B28, marking form: a CONFIRMED that only exists because the harness chose None with no sign in the code."""

import pytest

from research_pipeline.verify.grounding import ground
from research_pipeline.verify.hypothesis import BugHypothesis
from research_pipeline.verify.none_origin import NoneOrigin, invented_none

# Shapes of the three boto3 leads of 17/12/2026, and the cases where None is expected.
SOURCE = '''
from typing import Optional


def create_tags(self, **kwargs):
    client = self.meta.client
    return client


def delete_tags(self, **kwargs):
    return self.id


class Factory:
    def names(self, subresources):
        return [s.name for s in subresources]

    def method_on_self(self):
        return self.client.go()

    def with_default(self, items=None):
        return [i for i in items]

    def annotated(self, items: Optional[list]):
        return [i for i in items]

    def checked_elsewhere(self):
        return self.cache.get("k")

    def reset(self):
        if self.cache is None:
            self.cache = {}

    def has(self, name, attrs):
        return name in attrs

    def local(self, d):
        found = d.get("k")
        return found.name
'''


def _origin(function, expression, message):
    h = BugHypothesis(file="m.py", function=function, suspect_expression=expression, line=0)
    grounded = ground(h, SOURCE)
    assert not hasattr(grounded, "reason"), grounded
    return invented_none(SOURCE, grounded, message)


@pytest.mark.parametrize("function, expression, message, invented", [
    ("create_tags", "self.meta.client", "'NoneType' object has no attribute 'client'", ("self.meta",)),
    ("delete_tags", "self.id", "'NoneType' object has no attribute 'id'", ("self",)),
    ("Factory.names", "[s.name for s in subresources]", "'NoneType' object is not iterable", ("subresources",)),
    ("Factory.method_on_self", "self.client.go()", "'NoneType' object has no attribute 'go'", ("self.client",)),
    ("Factory.has", "name in attrs", "argument of type 'NoneType' is not a container or iterable", ("attrs",)),
])
def test_a_none_the_code_gives_no_reason_for_is_marked(function, expression, message, invented):
    assert _origin(function, expression, message).invented == invented


@pytest.mark.parametrize("function, expression, message", [
    ("Factory.with_default", "[i for i in items]", "'NoneType' object is not iterable"),
    ("Factory.annotated", "[i for i in items]", "'NoneType' object is not iterable"),
    ("Factory.checked_elsewhere", 'self.cache.get("k")', "'NoneType' object has no attribute 'get'"),
    ("Factory.local", "found.name", "'NoneType' object has no attribute 'name'"),
    ("Factory.names", "[s.name for s in subresources]", "division by zero"),
])
def test_a_none_with_evidence_or_from_the_code_itself_keeps_the_verdict(function, expression, message):
    origin = _origin(function, expression, message)
    assert origin.checked and origin.invented == ()


def test_the_record_says_it_is_a_static_check():
    assert NoneOrigin(True, ("self.meta",)).to_dict() == {"checked": True, "invented": ["self.meta"],
                                                          "method": "static"}


def test_profile_completo_turns_the_none_check_on():
    from main import build_parser

    assert build_parser().parse_args(["--mode", "scan", "--input", ".", "--profile", "completo"]).none_check
    assert not build_parser().parse_args(["--mode", "scan", "--input", "."]).none_check
