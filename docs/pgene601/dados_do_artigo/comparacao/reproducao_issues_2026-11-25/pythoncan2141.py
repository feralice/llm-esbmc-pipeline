FILTER_11 = 34
FILTER_29 = 35

def buffer_size(parameter: int) -> int:
    if parameter == FILTER_11 or FILTER_29:
        return 8
    return 4

p = nondet_int()
__ESBMC_assume(p != FILTER_11 and p != FILTER_29)
assert buffer_size(p) == 4
