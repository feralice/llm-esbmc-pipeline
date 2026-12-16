# Adapted from QuixBugs (https://github.com/jkoppel/QuixBugs, MIT license, James Koppel) through the
# SV-Benchmarks collection (python/quixbugs, SPDX-FileCopyrightText 2026 Bruno Farias).
# The SV-COMP harness was removed; see ground_truths.json.

def bucketsort(arr, k):
    counts = [0] * k
    for x in arr:
        counts[x] += 1

    sorted_arr = []
    for i, count in enumerate(counts):
        sorted_arr.extend([i] * count)

    return sorted_arr
