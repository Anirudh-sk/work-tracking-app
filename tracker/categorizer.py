"""Decides whether a window is tracked at all, and if so what category it belongs to."""


class Categorizer:
    def __init__(self, config: dict):
        self.blocklist_procs = [p.lower() for p in config["blocklist"].get("process_contains", [])]
        self.blocklist_titles = [t.lower() for t in config["blocklist"].get("title_contains", [])]
        self.rules = config["category_rules"]
        self.default_category = config.get("default_category", "Other Work")

    def is_blocked(self, process_name: str, title: str) -> bool:
        proc = (process_name or "").lower()
        ttl = (title or "").lower()
        if any(p in proc for p in self.blocklist_procs):
            return True
        if any(t in ttl for t in self.blocklist_titles):
            return True
        return False

    def categorize(self, process_name: str, title: str) -> str:
        proc = (process_name or "").lower()
        ttl = (title or "").lower()
        haystack = f"{proc} {ttl}"
        for rule in self.rules:
            for needle in rule["match"]:
                if needle.lower() in haystack:
                    return rule["category"]
        return self.default_category
