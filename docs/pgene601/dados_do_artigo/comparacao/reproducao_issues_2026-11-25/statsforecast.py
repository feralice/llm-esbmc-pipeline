def conformity(n_windows: int, n_samples: int, h: int) -> int:
    n_windows = min(n_windows, (n_samples - 1) // h)
    return n_windows

nw = nondet_int()
ns = nondet_int()
h = nondet_int()
__ESBMC_assume(nw >= 2)
conformity(nw, ns, h)
