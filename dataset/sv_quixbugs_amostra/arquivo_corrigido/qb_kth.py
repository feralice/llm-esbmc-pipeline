# Adapted from QuixBugs (https://github.com/jkoppel/QuixBugs, MIT license, James Koppel) through the
# SV-Benchmarks collection (python/quixbugs, SPDX-FileCopyrightText 2026 Bruno Farias).
# The SV-COMP harness was removed; see ground_truths.json.

def kth(arr, k):
    pivot = arr[0]
    below = [x for x in arr if x < pivot]
    above = [x for x in arr if x > pivot]

    num_less = len(below)
    num_lessoreq = len(arr) - len(above)

    if k < num_less:
        return kth(below, k)
    elif k >= num_lessoreq:
        return kth(above, k - num_lessoreq)
    else:
        return pivot
