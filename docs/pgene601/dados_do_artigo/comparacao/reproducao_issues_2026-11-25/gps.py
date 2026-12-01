def sats(data: list) -> list:
    out = []
    for x in data[2:-4]:
        if x:
            out.append(x)
    return out

data = ["A", "3", "01", "02", "03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "1.5", "1.2", "0.9"]
assert len(sats(data)) == 12
