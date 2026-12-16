# Adapted from QuixBugs (https://github.com/jkoppel/QuixBugs, MIT license, James Koppel) through the
# SV-Benchmarks collection (python/quixbugs, SPDX-FileCopyrightText 2026 Bruno Farias).
# The SV-COMP harness was removed; see ground_truths.json.

import string


def to_base(num, b):
    result = ''
    alphabet = string.digits + string.ascii_uppercase
    while num > 0:
        i = num % b
        num = num // b
        result = alphabet[i] + result
    return result
