def get_seasonality(base_seasonality: int, n: int) -> int:
    seasonality, remainder = divmod(base_seasonality, n)
    if not remainder:
        return seasonality
    return 1

base = nondet_int()
n = nondet_int()
get_seasonality(base, n)
