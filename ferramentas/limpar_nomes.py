# -*- coding: utf-8 -*-
"""
Limpa nomes de arquivos bagunçados por assinadores digitais.

Assinador digital costuma devolver o arquivo assim:
    "SAO_JOSE_DOS_CAMPOS_SP_assinado.pdf"

Quando o original era:
    "SAO JOSE DOS CAMPOS SP.pdf"

Esta ferramenta desfaz: remove o marcador do fim e troca "_" por espaço.

Uso:
    python limpar_nomes.py PASTA                      # simula, não renomeia
    python limpar_nomes.py PASTA --aplicar            # renomeia de verdade
    python limpar_nomes.py PASTA --marcador signed    # outro marcador
    python limpar_nomes.py PASTA --ext .pdf .docx     # outras extensões
"""

import argparse
import re
import sys
from pathlib import Path

try:  # símbolos legíveis em qualquer terminal do Windows
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def limpar(nome_sem_extensao, marcador):
    """Remove o marcador do fim (mesmo repetido) e devolve espaços no lugar de _."""
    padrao = r"[ _-]*" + re.escape(marcador) + r"$"
    novo = nome_sem_extensao
    while True:
        sem_marcador = re.sub(padrao, "", novo, flags=re.IGNORECASE)
        if sem_marcador == novo:
            break
        novo = sem_marcador
    novo = novo.replace("_", " ")
    return re.sub(r"\s+", " ", novo).strip()


def destino_livre(caminho, permitir_sufixo):
    """Evita sobrescrever arquivo existente."""
    if not caminho.exists():
        return caminho
    if not permitir_sufixo:
        return None
    for n in range(2, 100):
        alternativa = caminho.with_name(f"{caminho.stem} ({n}){caminho.suffix}")
        if not alternativa.exists():
            return alternativa
    return None


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pasta", type=Path, help="pasta com os arquivos")
    p.add_argument("--aplicar", action="store_true",
                   help="renomeia de verdade (sem esta opção, apenas simula)")
    p.add_argument("--marcador", default="assinado",
                   help="palavra que o assinador acrescenta (padrão: assinado)")
    p.add_argument("--ext", nargs="+", default=[".pdf", ".pptx", ".docx"],
                   help="extensões consideradas")
    p.add_argument("--numerar-repetido", action="store_true",
                   help="se o destino já existir, cria 'nome (2).ext'")
    args = p.parse_args()

    if not args.pasta.is_dir():
        print(f"✗ pasta não encontrada: {args.pasta}")
        return 1

    extensoes = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in args.ext}
    renomeados = ignorados = conflitos = 0

    print(f"\n{'RENOMEANDO' if args.aplicar else 'SIMULAÇÃO (nada será alterado)'}")
    print(f"pasta: {args.pasta}\n")

    for arquivo in sorted(args.pasta.iterdir()):
        if not arquivo.is_file() or arquivo.suffix.lower() not in extensoes:
            continue

        novo_nome = limpar(arquivo.stem, args.marcador)
        if not novo_nome or novo_nome == arquivo.stem:
            ignorados += 1
            continue

        destino = destino_livre(arquivo.with_name(novo_nome + arquivo.suffix),
                                args.numerar_repetido)
        if destino is None:
            print(f"  ⚠ já existe, pulando: {novo_nome}{arquivo.suffix}")
            conflitos += 1
            continue

        print(f"  {arquivo.name}\n    → {destino.name}")
        if args.aplicar:
            arquivo.rename(destino)
        renomeados += 1

    print(f"\n{renomeados} arquivo(s) {'renomeado(s)' if args.aplicar else 'seriam renomeados'}"
          f" | {ignorados} sem alteração | {conflitos} conflito(s)")
    if not args.aplicar and renomeados:
        print("Confira a lista acima e rode de novo com --aplicar")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
