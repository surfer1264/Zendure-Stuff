import json
from urllib.parse import parse_qs
class Shelly:
    """Mock wie zendash_watch: preManual, fillManualStopDefaults, Keys
    nacheinander. mode: None | "lose" (schreibt alles, Antwort geht
    verloren) | "half" (bricht nach 2 Keys ab)."""
    def __init__(self, n):
        self.dev = {i: {"da": 1, "rv": 1, "il": 0} for i in range(n)}
        self.soc = {i: 20 for i in range(n)}
        self.pre = {}
        self.calls = []
        self.mode = None
    def manual(self, i, d=None):
        d = d or self.dev[i]
        return not d["da"] and not d["rv"] and d["il"] > 0
    def get(self, endpoint, query, timeout):
        if endpoint == "config_api":
            return json.dumps({"watchdog": {"enabled": True, "minVoltReset": 3.1}, "dischargeFixed": 0,
                               "dischargeStartupPower": 40,
                               "devices": [{"id": i, "label": "SF%d" % i, "watch": True, "maxInputPower": 800,
                                            "maxOutput": 800, "dischargeAllowed": bool(d["da"]),
                                            "reverse": bool(d["rv"]), "inputLimit": d["il"]}
                                           for i, d in self.dev.items()]}).encode()
        if endpoint == "status_api":
            return json.dumps({"hubs": [{"id": i, "soc": self.soc[i], "socLimit": 0, "online": True, "minVol": 330}
                                        for i in self.dev]}).encode()
        data = json.loads(parse_qs(query)["data"][0])
        self.calls.append(dict(data))
        for k in list(data):
            if k.endswith("_inputLimit") and int(data[k]) == 0:
                i = int(k[8:k.index("_", 8)])
                if self.manual(i):
                    r = self.pre.get(i) or {"da": 1, "rv": 1}
                    data.setdefault("zdmc_dev%d_dischargeAllowed" % i, r["da"])
                    data.setdefault("zdmc_dev%d_reverse" % i, r["rv"])
        new = {i: dict(v) for i, v in self.dev.items()}
        for k, v in data.items():
            if k.startswith("zdmc_dev"):
                i = int(k[8:k.index("_", 8)])
                f = k[k.index("_", 8) + 1:]
                new[i][{"dischargeAllowed": "da", "reverse": "rv", "inputLimit": "il"}[f]] = int(v)
        for i in new:
            if self.manual(i, new[i]) and not self.manual(i):
                self.pre[i] = {"da": self.dev[i]["da"], "rv": self.dev[i]["rv"]}
        keys = list(data)
        if self.mode == "half":
            for k in keys[:2]:
                i = int(k[8:k.index("_", 8)]); f = k[k.index("_", 8) + 1:]
                self.dev[i][{"dischargeAllowed": "da", "reverse": "rv", "inputLimit": "il"}[f]] = int(data[k])
            raise TimeoutError("timed out")
        self.dev = new
        if self.mode == "lose":
            raise TimeoutError("timed out")
        return b'{"success":true}'

