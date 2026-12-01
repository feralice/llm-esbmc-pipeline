def stored_left(kw_left: int) -> int:
    return kw_left or -1

kw = 0
assert stored_left(kw) == 0
