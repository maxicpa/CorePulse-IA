"""Descarga una vez el modelo local de memoria y comprueba sus dimensiones."""
from pathlib import Path
import argparse
import json
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "core"))
from corepulse_ai.agent.semantic import MODEL_NAME, get_encoder, prepare_model

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Comprueba la caché sin descargar.")
    args = parser.parse_args()
    if args.offline:
        result = {"model": MODEL_NAME, "dimensions": len(get_encoder().encode(["equipo con sobrecalentamiento"])[0])}
    else:
        result = prepare_model()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    print("PASS: memoria semántica local preparada.")
