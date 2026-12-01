class A:
    def __init__(self, t: tuple[int, int]) -> None:
        self.a, self.b = t


x = A((1, 2))
assert x.a == 1 and x.b == 2
