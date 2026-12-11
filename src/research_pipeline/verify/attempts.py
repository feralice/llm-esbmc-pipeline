"""Specification preparation, separated from attempt scheduling and verdict policy."""

from .caller_facts import CallerFacts, guard_assumptions, usage_problems
from .grounding import Grounded
from .spec import InputSpec, parse_spec, shape_unpacked, spec_problems


def prepare_spec(text: str, grounded: Grounded, facts: CallerFacts | None, *, require_property: bool,
                 use_guards: bool = True) -> tuple[InputSpec | None, list[str], tuple[str, ...]]:
    """``use_guards=False`` keeps the callers' type facts but adds none of their guards as assumptions: a public
    function can be called from outside the repository, where those guards need not hold (idea B6)."""
    assumed: tuple[str, ...] = ()
    try:
        spec = shape_unpacked(parse_spec(text), grounded)
        problems = spec_problems(spec, grounded, require_property=require_property)
        if not problems and facts is not None:
            if use_guards:
                assumed, contradicted = guard_assumptions(facts, spec, grounded)
            else:
                contradicted = []
            problems = usage_problems(spec, grounded, facts) + contradicted
    except ValueError as exc:
        return None, [str(exc)], ()
    return spec, problems, assumed
