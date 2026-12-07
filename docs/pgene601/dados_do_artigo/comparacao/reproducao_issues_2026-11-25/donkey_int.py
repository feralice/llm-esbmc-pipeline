def map_range(x: int, X_min: int, X_max: int, Y_min: int, Y_max: int) -> int:
    X_range = X_max - X_min
    Y_range = Y_max - Y_min
    XY_ratio = X_range / Y_range
    y = ((x - X_min) / XY_ratio + Y_min) // 1
    return int(y)

md = nondet_int()
__ESBMC_assume(md >= -3 and md <= 3)
map_range(0, -1, 1, -md, md)
