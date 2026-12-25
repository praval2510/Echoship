"""Optional CPU encoder. Bounded, content-addressed cache of target vectors only."""

from collections import OrderedDict
from threading import Lock

from backend.services.target_schema import normalize


class DenseSearch:
    def __init__(self, model: str, revision: str):
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(
            model, revision=revision or None, local_files_only=True, device="cpu"
        )
        self.lock = Lock()
        self.indexes = OrderedDict()

    def search(self, schema, profiles):
        import faiss

        if not profiles:
            return []
        with self.lock:
            key = (schema["workspace"], schema["_id"], schema["digest"])
            if key not in self.indexes:
                docs = [
                    " | ".join(
                        [
                            normalize(f["field_name"]),
                            f["category"],
                            f["datatype"],
                            " ".join(f["aliases"]),
                            f["description"],
                        ]
                    )
                    for f in schema["fields"]
                ]
                vectors = self.model.encode(docs, normalize_embeddings=True, show_progress_bar=False)
                index = faiss.IndexFlatIP(vectors.shape[1])
                index.add(vectors)
                self.indexes[key] = index
                if len(self.indexes) > 4:
                    self.indexes.popitem(last=False)
            self.indexes.move_to_end(key)
            queries = [f"{normalize(p['name'])} | {p['dtype']}" for p in profiles]
            vectors = self.model.encode(queries, normalize_embeddings=True, show_progress_bar=False)
            scores, ids = self.indexes[key].search(vectors, min(10, len(schema["fields"])))
            return [
                {
                    schema["fields"][i]["field_name"]: round(float(s), 4)
                    for i, s in zip(row, similarities, strict=True)
                    if i >= 0
                }
                for row, similarities in zip(ids, scores, strict=True)
            ]
