from collections import defaultdict

from rapidfuzz import fuzz, process

from backend.services.target_schema import normalize


class LexicalIndex:
    def __init__(self, fields):
        self.labels = defaultdict(set)
        for f in fields:
            for label in [f["field_name"], *f["aliases"]]:
                if key := normalize(label):
                    self.labels[key].add(f["field_name"])
        self.choices = list(self.labels)

    def retrieve(self, key, limit=10):
        ranked = {}
        if key:
            for label, score, _ in process.extract(
                key, self.choices, scorer=fuzz.token_sort_ratio, limit=limit, score_cutoff=38
            ):
                for target in sorted(self.labels[label]):
                    ranked.setdefault(target, round(score / 100, 4))
        return ranked
