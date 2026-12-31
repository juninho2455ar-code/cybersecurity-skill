#!/usr/bin/env python3
"""Read-only SHA-256 consistency check of cybersecurity archive contents.
The manifest is not a signature and does not authenticate the publisher.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import sys

NAME="MANIFEST.sha256"
LINE=re.compile(r"([a-f0-9]{64})  ([A-Za-z0-9_.\-/]+)\Z")
MAX_BYTES=2*1024*1024

def ignored(path):
    return "__pycache__" in path.parts or path.suffix==".pyc"

def verify(root):
    root=Path(root).resolve()
    manifest=root/NAME
    if not manifest.is_file() or manifest.is_symlink() or manifest.stat().st_size>MAX_BYTES:
        return {"status":"failed","issues":["manifesto indisponível ou inválido"],"verified_files":0}
    issues=[];entries={}
    try:
        for line in manifest.read_text(encoding="utf-8").splitlines():
            m=LINE.fullmatch(line)
            if m is None:
                issues.append("linha de manifesto inválida");continue
            digest,name=m.groups();p=PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or p.as_posix()!=name or name==NAME or name in entries:
                issues.append("caminho inválido ou repetido no manifesto");continue
            entries[name]=digest
    except (OSError,UnicodeError):
        return {"status":"failed","issues":["manifesto ilegível"],"verified_files":0}
    if not entries:issues.append("manifesto vazio")
    seen=set();verified=0
    for f in sorted(root.rglob("*")):
        rel=f.relative_to(root)
        if f.is_symlink():
            issues.append("link simbólico não permitido");continue
        if ignored(rel) or rel.as_posix()==NAME:continue
        if f.is_dir():continue
        key=rel.as_posix();seen.add(key)
        if key not in entries:
            issues.append("arquivo extra não registrado");continue
        try:
            f.resolve().relative_to(root)
            if not f.is_file() or f.stat().st_size>MAX_BYTES:
                raise ValueError("type or size")
            with f.open("rb") as stream:
                data=stream.read(MAX_BYTES+1)
            if len(data)>MAX_BYTES or hashlib.sha256(data).hexdigest()!=entries[key]:
                issues.append("conteúdo não corresponde ao manifesto")
            else:verified+=1
        except (OSError,ValueError,RuntimeError):
            issues.append("arquivo indisponível ou inválido")
    if set(entries)-seen:issues.append("arquivo listado ausente")
    return {"status":"ok" if not issues else "failed","issues":issues,"verified_files":verified,
            "limitation":"Integridade local em relação ao manifesto recebido (ignora arquivos regulares de cache Python; requer árvore estável e confiável); não comprova assinatura, autenticidade ou segurança."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",default=str(Path(__file__).resolve().parents[1]))
    args=p.parse_args()
    result=verify(args.root)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    return 0 if result["status"]=="ok" else 1

if __name__=="__main__":
    sys.exit(main())
