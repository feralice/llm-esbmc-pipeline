def msg(prop: int, propname: str) -> str:
    return f"Property '{prop}' must not exist more than once"

m = msg(1, "Payload Format Indicator")
assert "Payload Format Indicator" in m
