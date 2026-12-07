class Logger:
    def __init__(self):
        self.first = ""
        self.second = 0

    def debug(self, msg: str, first: str, second: int) -> None:
        self.first = first
        self.second = second

logger = Logger()

def truncate(text: str, max_length: int) -> str:
    if len(text) > max_length:
        logger.debug("Truncating following value to maximum length of %s: %s", text, max_length)
        return text[:max_length]
    return text

r = truncate("xxxxxxxxxx", 4)
assert logger.first == "4"
