def load(cfg: dict) -> None:
    if "bustype" in cfg:
        if "interface" not in cfg or not cfg["interface"]:
            cfg["interface"] = cfg["bustype"]
        del cfg["bustype"]

cfg = {"bustype": "virtual", "channel": "0"}
load(cfg)
assert "bustype" in cfg
