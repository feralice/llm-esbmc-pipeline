def export_eds(creation: str, file_info: dict = {}) -> str:
    file_info.setdefault("CreationDate", creation)
    return file_info["CreationDate"]

a = export_eds("01-01-2001")
b = export_eds("02-02-2002")
assert b == "02-02-2002"
