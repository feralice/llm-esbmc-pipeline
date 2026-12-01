from datetime import datetime

d = datetime(2026, 11, 18, 15, 45)
s = d.strftime("%I:%m%p")
assert s == "03:45PM"
