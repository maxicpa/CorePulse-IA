"""Empaqueta código, informe y evidencias de EP2 sin estado temporal del equipo."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_ROOT = "CorePulse-IA"
OUTPUT_DIR = ROOT.parent / f"{ROOT.name}_Paquetes"


def create_rar(zip_path: Path) -> Path:
    candidates = [shutil.which("Rar.exe")]
    for variable in ("ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(variable):
            candidates.append(str(Path(os.environ[variable]) / "WinRAR" / "Rar.exe"))
    rar = next((Path(p) for p in candidates if p and Path(p).is_file()), None)
    if rar is None:
        raise FileNotFoundError(f"No se encontró Rar.exe de WinRAR. El ZIP ya está listo en {zip_path}.")
    target = zip_path.with_suffix(".rar")
    # Se comprime una copia limpia del ZIP, no el estado privado de la carpeta de trabajo.
    with tempfile.TemporaryDirectory(prefix="corepulse_ep2_") as temporary:
        staging = Path(temporary).resolve()
        temp_root = Path(tempfile.gettempdir()).resolve()
        assert staging.parent == temp_root and staging.name.startswith("corepulse_ep2_")
        with ZipFile(zip_path) as archive:
            for name in archive.namelist():
                assert (staging / name).resolve().is_relative_to(staging), name
            archive.extractall(staging)
        candidate = staging / target.name
        options = dict(cwd=staging, capture_output=True, timeout=180,
                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        for arguments in (["a", "-r", "-idq", "-cfg-", "-y", str(candidate), ARCHIVE_ROOT],
                          ["t", "-idq", "-cfg-", str(candidate)]):
            result = subprocess.run([str(rar), *arguments], **options)
            if result.returncode:
                detail = (result.stdout + result.stderr).decode("utf-8", errors="replace")[-1600:]
                raise RuntimeError(f"WinRAR terminó con código {result.returncode}: {detail}")
        shutil.copyfile(candidate, target)
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rar", action="store_true", help="Genera también un RAR usando WinRAR instalado.")
    args = parser.parse_args()
    status = json.loads((ROOT / "evidence/ep2/ultima_validacion.json").read_text(encoding="utf-8"))
    assert status["all_passed"]
    output = OUTPUT_DIR.resolve()
    assert output.parent == ROOT.parent.resolve() and not output.is_relative_to(ROOT)
    output.mkdir(exist_ok=True)
    paths = set()
    for name in ("core", "docs", "documentos", "tests", "tools", "scripts", "examples", "knowledge", ".github"):
        for path in (ROOT / name).rglob("*"):
            if (path.is_file() and "__pycache__" not in path.parts
                    and path.suffix.lower() not in {".pyc", ".zip", ".rar", ".7z"}):
                paths.add(path)
    for name in ("README.md", "LEEME_PRIMERO_EP2.md", "COMO_CORROBORAR_EP2.md", ".gitignore", ".env.example", "requirements.txt",
                 "pyproject.toml", "VERSION_EP2.txt", "evidence/ep2/corroboracion_entrega.json",
                 "evidence/ep2/ultima_validacion.json", "evidence/ep2/README.md"):
        paths.add(ROOT / name)
    for name in (status["evidence_directory"], "evidence/pruebas"):
        paths.update(p for p in (ROOT / name).rglob("*") if p.is_file())
    entries = {}
    for path in paths:
        assert path.is_file() and path.resolve().is_relative_to(ROOT), path
        assert path.name != ".env" and ".corepulse_agent" not in path.parts
        assert path.suffix.lower() not in {".zip", ".rar", ".7z"}, path
        if path.suffix in {".py", ".md", ".json", ".js", ".txt", ".html", ".env", ".example"}:
            assert not re.search(rb"gsk_[A-Za-z0-9]{30,}", path.read_bytes()), path
        entries[path.relative_to(ROOT).as_posix()] = path
    assert "documentos/Informe_EP2_CorePulse_IA.pdf" in entries
    assert "documentos/Presentacion_EP2_CorePulse_IA.pptx" in entries
    manifest = output / "MANIFEST_SHA256_EP2.txt"
    manifest.write_text("\n".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {name}"
                                  for name, p in sorted(entries.items())) + "\n", encoding="utf-8")
    entries[manifest.name] = manifest
    target = output / "CorePulse_IA_EP2_entrega.zip"
    with ZipFile(target, "w", compression=ZIP_DEFLATED) as archive:
        for name, path in sorted(entries.items()):
            archive.write(path, ARCHIVE_ROOT + "/" + name)
    with ZipFile(target) as archive:
        assert archive.testzip() is None
        assert not any(n.lower().endswith((".zip", ".rar", ".7z")) for n in archive.namelist())
    print(f"ZIP listo: {target}\nArchivos: {len(entries)}\nTamaño: {target.stat().st_size:,} bytes")
    if args.rar:
        rar_path = create_rar(target)
        print(f"RAR listo y comprobado: {rar_path}\nTamaño: {rar_path.stat().st_size:,} bytes")
    print("Incluye el informe PDF y la presentación PPTX actualizados dentro de CorePulse-IA/documentos/.")


if __name__ == "__main__":
    main()
