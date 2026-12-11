import ast

from research_pipeline.verify.inline_rule import MAX_LINES, code_lines, reason_to_stub, should_inline


def reason(source: str) -> str:
    return reason_to_stub(ast.parse(source).body[0], source)


def test_small_straight_function_is_copied():
    assert should_inline(ast.parse("def f(x):\n    return x + 1\n").body[0], "def f(x):\n    return x + 1\n")


def test_loops_and_comprehensions_become_stubs():
    assert reason("def f(xs):\n    for x in xs:\n        pass\n") == "has a loop"
    assert reason("def f(n):\n    while n:\n        n -= 1\n") == "has a loop"
    assert reason("def f(xs):\n    return [x for x in xs]\n") == "has a loop"


def test_recursion_direct_and_through_self():
    assert reason("def f(n):\n    return f(n - 1)\n") == "calls itself"
    assert reason("def f(self, n):\n    return self.f(n - 1)\n") == "calls itself"


def test_star_arguments_become_stubs():
    assert reason("def f(*args):\n    return 1\n") == "has *args or **kwargs"
    assert reason("def f(a, **kw):\n    return 1\n") == "has *args or **kwargs"


def test_calling_a_parameter_becomes_stub():
    assert reason("def f(callback, x):\n    return callback(x)\n") == "calls a function received as an argument"


def test_length_counts_only_code_lines():
    body = "".join(f"    x{i} = {i}\n" for i in range(MAX_LINES - 1))
    commented = "def f():\n    # a comment\n\n" + body
    assert code_lines(commented) == MAX_LINES and reason(commented) == ""
    assert reason(commented + "    y = 0\n") == f"more than {MAX_LINES} lines"
