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


KEYS = '''
def prepare(request_dict, agent):
    r = request_dict
    headers = r['headers']
    return headers


def build(model):
    shape = {'type': model['type']}
    if 'documentation' in model:
        shape['documentation'] = model['documentation']
    return shape


def optional_key(spec):
    if 'type' not in spec:
        return None
    return spec['type']


def handled(other):
    try:
        return other['type']
    except KeyError:
        return None


def walk(data, path):
    d = data
    for step in path:
        d = d[step]
    return d
'''


def _key(function, expression):
    from research_pipeline.verify.none_origin import invented_missing_key

    h = BugHypothesis(file="k.py", function=function, suspect_expression=expression, line=0)
    grounded = ground(h, KEYS)
    assert not hasattr(grounded, "reason"), grounded
    return invented_missing_key(KEYS, grounded, "KeyError").invented


@pytest.mark.parametrize("function, expression, invented", [
    ("prepare", "r['headers']", ("request_dict",)),   # botocore prepare_request_dict, through a local alias
    # 'documentation' is optional, 'type' is not. The evidence is searched in the whole module by the receiver's
    # text, so the other cases use other names.
    ("build", "model['type']", ("model",)),
    ("optional_key", "spec['type']", ()),
    ("handled", "other['type']", ()),
    ("walk", "d[step]", ()),                           # d changes in the loop: not an alias of an input
])
def test_a_missing_key_is_marked_only_when_the_code_never_treats_it_as_optional(function, expression, invented):
    assert _key(function, expression) == invented


COLLECTIONS = '''
from typing import Optional


def validate_cors(route_methods):
    return [entry for entry in route_methods.values() if entry.cors]


def validate_cors_optional(opt_routes: dict[str, Optional[object]]):
    return [opt_entry for opt_entry in opt_routes.values() if opt_entry.cors]


def validate_cors_checked(checked_routes):
    return [checked_entry for checked_entry in checked_routes.values() if checked_entry is not None and checked_entry.cors]


def iterate_items(mapping):
    out = []
    for k, v in mapping.items():
        out.append(v.name)
    return out


def to_boto(member_name_to_type, member_name):
    return member_name_to_type.get(member_name, (None, None))
'''


@pytest.mark.parametrize("function, expression, message, invented", [
    ("validate_cors", "entry.cors", "'NoneType' object has no attribute 'cors'", ("route_methods[*]",)),
    ("validate_cors_optional", "opt_entry.cors", "'NoneType' object has no attribute 'cors'", ()),
    ("validate_cors_checked", "checked_entry.cors", "'NoneType' object has no attribute 'cors'", ()),
    ("iterate_items", "v.name", "'NoneType' object has no attribute 'name'", ("mapping[*]",)),
    ("to_boto", "member_name_to_type.get(member_name, (None, None))",
     "'NoneType' object has no attribute 'get'", ("member_name_to_type",)),
])
def test_none_inside_input_collection_and_json_null_expression(function, expression, message, invented):
    h = BugHypothesis(file="c.py", function=function, suspect_expression=expression, line=0)
    grounded = ground(h, COLLECTIONS)
    assert not hasattr(grounded, "reason"), grounded
    assert invented_none(COLLECTIONS, grounded, message).invented == invented
