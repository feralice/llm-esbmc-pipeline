def adjust_xmax(xmax: int, timemax: int) -> int:
    if timemax > xmax - 30:
        xmax = xmax + 360
    return xmax

xmax = nondet_int()
timemax = nondet_int()
__ESBMC_assume(xmax >= 0 and xmax <= 100000)
__ESBMC_assume(timemax >= 0 and timemax <= 100000)
r = adjust_xmax(xmax, timemax)
assert r >= timemax
