class Msg:
    def __init__(self, name: str, signals: dict):
        self.name = name
        self.signals = signals

def filt(message: Msg, dbname: str, signals: dict):
    if message.name == dbname and all(message.signals[name] == signals[name] for name in signals):
        return message.signals
    return None

m = Msg("M", {"Mux": 1, "B": 5})
filt(m, "M", {"Mux": 0, "A": 7})
