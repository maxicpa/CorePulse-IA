"""Embeddings multilingües locales para recuperar antecedentes por significado."""
from __future__ import annotations

from functools import lru_cache
import math
import os
from pathlib import Path

MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DIMENSIONS = 384
MIN_SIMILARITY = 0.25


class SemanticMemoryUnavailable(RuntimeError):
    pass


def cache_directory() -> Path:
    override = os.environ.get("COREPULSE_EMBED_CACHE")
    if override:
        return Path(override).expanduser()
    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".cache"))
    return base / "CorePulse" / "embeddings"


class SemanticEncoder:
    def __init__(self, *, allow_download: bool = False):
        try:
            from fastembed import TextEmbedding
            self.model = TextEmbedding(model_name=MODEL_NAME, cache_dir=str(cache_directory()),
                                       threads=2, providers=["CPUExecutionProvider"],
                                       local_files_only=not allow_download)
        except Exception as exc:
            raise SemanticMemoryUnavailable(
                "Memoria semántica no disponible. Instala requirements.txt y ejecuta "
                "python tools/preparar_memoria_semantica.py una vez con internet. "
                "Después el modelo funciona localmente sin conexión.") from exc

    def encode(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for item in self.model.embed(texts, batch_size=32):
            values = [float(x) for x in item]
            norm = math.sqrt(sum(x * x for x in values))
            if len(values) != DIMENSIONS or not norm:
                raise SemanticMemoryUnavailable("El modelo devolvió un embedding inválido.")
            vectors.append([x / norm for x in values])
        return vectors


@lru_cache(maxsize=1)
def get_encoder() -> SemanticEncoder:
    return SemanticEncoder()


def prepare_model() -> dict:
    encoder = SemanticEncoder(allow_download=True)
    vector = encoder.encode(["Comprobar recuperación de contexto semántico."])[0]
    return {"backend": "fastembed", "model": MODEL_NAME, "dimensions": len(vector),
            "metric": "cosine", "cache_directory": str(cache_directory())}
