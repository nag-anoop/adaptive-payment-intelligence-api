import hashlib
import math
import re


class EmbeddingService:
    def __init__(self, dimensions: int = 64) -> None:
        self.dimensions = dimensions

    def tokenize(self, text: str) -> list[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in self.tokenize(text):
            digest = hashlib.sha256(token.encode()).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0
        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [round(value / norm, 6) for value in vector]

    def similarity(self, left: list[float], right: list[float]) -> float:
        return round(sum(a * b for a, b in zip(left, right)), 6)
