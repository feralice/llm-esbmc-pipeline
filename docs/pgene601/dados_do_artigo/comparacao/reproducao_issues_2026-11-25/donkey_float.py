def map_range_float(x: float, X_min: float, X_max: float, Y_min: float, Y_max: float) -> float:
    X_range = X_max - X_min
    Y_range = Y_max - Y_min
    XY_ratio = X_range / Y_range
    y = ((x - X_min) / XY_ratio + Y_min)
    return round(y, 2)

md = nondet_float()
map_range_float(0.0, -1.0, 1.0, -md, md)
