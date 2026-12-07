def marker_kind(arg: str) -> int:
    if arg.startswith(":"):
        if arg == ":hex":
            return 1
        elif arg == ":str":
            return 2
        else:
            return 3
    return 0
