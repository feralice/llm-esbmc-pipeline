import json


def f(s: str) -> int:
    try:
        return int(s)
    except json.JSONDecodeError:
        return -1


assert f("1") == 1
