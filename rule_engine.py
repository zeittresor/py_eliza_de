
import json, pathlib, re, random

class RuleEngine:
    def __init__(self, rules_dir: pathlib.Path):
        self.rules = {}
        self._load_rules(rules_dir)

    def _load_rules(self, rules_dir: pathlib.Path):
        for p in rules_dir.glob("*.json"):
            try:
                obj = json.loads(p.read_text(encoding="utf-8"))
                topic = obj.get("topic", p.stem)
                compiled = []
                for entry in obj.get("patterns", []):
                    pat = entry.get("pattern", ".*")
                    resp = entry.get("responses", [])
                    try:
                        rx = re.compile(pat, re.IGNORECASE | re.UNICODE)
                    except re.error:
                        rx = re.compile(".*", re.IGNORECASE | re.UNICODE)
                    compiled.append((rx, resp))
                self.rules[topic] = compiled
            except Exception:
                continue

    def respond(self, text: str, topic_key: str) -> str:
        for rx, responses in self.rules.get(topic_key, []):
            if rx.search(text):
                if responses:
                    return random.choice(responses)
        return random.choice([
            "Magst du das ein wenig genauer beschreiben?",
            "Welche Frage beschäftigt dich daran am meisten?",
            "Was wäre ein erster kleiner Schritt?",
        ])
