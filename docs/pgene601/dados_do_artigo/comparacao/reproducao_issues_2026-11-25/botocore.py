def truncate_args(text: str, max_length: int) -> tuple:
    return (text, max_length)

args = truncate_args("xxxxxxxxxx", 4)
assert args[0] == 4
