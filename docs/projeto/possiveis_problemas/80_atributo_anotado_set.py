class A:
    def __init__(self) -> None:
        self.items: set[int] = set()


a = A()
assert len(a.items) == 0
