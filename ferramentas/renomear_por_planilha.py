# -*- coding: utf-8 -*-
"""
Renomeia arquivos em lote usando uma planilha como índice.

Cenário clássico: você recebeu 80 PDFs nomeados pelo nome do município e
precisa entregá-los nomeados pelo número do processo, que está numa planilha.

A planilha precisa ter uma coluna que casa com o nome atual do arquivo e outra
com o nome novo. A comparação ignora acento, maiúscula/minúscula e sufixo
opcional (ex.: o " SP" no fim de "ARARAS SP.pdf").

Uso:
    python renomear_por_planilha.py PASTA planilha.xlsx --de B --para A
    python renomear_por_planilha.py PASTA planilha.xlsx --de B --para A --aplicar
    ... --prefixo "PI." --sufixo " - COMP" --linha-inicial 3
"""

import argparse
import re
import sys
import unicodedata
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

UFS = {"AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS",
       "MG", "PA", "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC",
       "SP", "SE", "TO"}


def normalizar(texto, remover_uf=True):
    """'Cabreúva SP.pdf' e 'CABREUVA' viram a mesma chave: 'CABREUVA'."""
    if texto is None:
        return ""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c)).upper()
    texto = re.sub(r"[_\-]+", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    if remover_uf:
        partes = texto.split(" ")
        if len(partes) > 1 and partes[-1] in UFS:
            texto = " ".join(partes[:-1])
    return texto


def limpar_para_nome(texto):
    """Remove os caracteres que o Windows não aceita em nome de arquivo."""
    return re.sub(r'[\\/:*?"<>|]', "-", str(texto)).strip()


def ler_indice(planilha, coluna_de, coluna_para, linha_inicial, aba):
    from openpyxl import load_workbook

    wb = load_workbook(planilha, data_only=True)
    ws = wb[aba] if aba else wb.active
    indice = {}
    for linha in range(linha_inicial, ws.max_row + 1):
        chave = ws[f"{coluna_de}{linha}"].value
        valor = ws[f"{coluna_para}{linha}"].value
        if chave and valor:
            indice[normalizar(chave)] = str(valor).strip()
    return indice


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pasta", type=Path)
    p.add_argument("planilha", type=Path)
    p.add_argument("--de", required=True, metavar="COLUNA",
                   help="coluna que casa com o nome ATUAL do arquivo (ex.: B)")
    p.add_argument("--para", required=True, metavar="COLUNA",
                   help="coluna com o nome NOVO (ex.: A)")
    p.add_argument("--aba", default=None, help="nome da aba (padrão: a primeira)")
    p.add_argument("--linha-inicial", type=int, default=2,
                   help="primeira linha com dados (padrão: 2)")
    p.add_argument("--prefixo", default="", help="texto antes do nome novo")
    p.add_argument("--sufixo", default="", help="texto depois do nome novo")
    p.add_argument("--ext", nargs="+", default=[".pdf"])
    p.add_argument("--manter-uf", action="store_true",
                   help="não ignora o sufixo de estado ao comparar")
    p.add_argument("--aplicar", action="store_true",
                   help="renomeia de verdade (sem esta opção, apenas simula)")
    args = p.parse_args()

    if not args.pasta.is_dir():
        print(f"✗ pasta não encontrada: {args.pasta}")
        return 1
    if not args.planilha.is_file():
        print(f"✗ planilha não encontrada: {args.planilha}")
        return 1

    indice = ler_indice(args.planilha, args.de.upper(), args.para.upper(),
                        args.linha_inicial, args.aba)
    print(f"\n{'RENOMEANDO' if args.aplicar else 'SIMULAÇÃO (nada será alterado)'}")
    print(f"{len(indice)} entradas lidas da planilha\n")

    extensoes = {e.lower() if e.startswith(".") else f".{e.lower()}" for e in args.ext}
    ok = sem_par = 0

    for arquivo in sorted(args.pasta.iterdir()):
        if not arquivo.is_file() or arquivo.suffix.lower() not in extensoes:
            continue

        chave = normalizar(arquivo.stem, remover_uf=not args.manter_uf)
        novo = indice.get(chave)
        if not novo:
            print(f"  ✗ sem correspondência na planilha: {arquivo.name}")
            sem_par += 1
            continue

        nome_final = limpar_para_nome(f"{args.prefixo}{novo}{args.sufixo}")
        destino = arquivo.with_name(nome_final + arquivo.suffix)
        if destino.exists() and destino != arquivo:
            print(f"  ⚠ destino já existe, pulando: {destino.name}")
            continue

        print(f"  {arquivo.name}\n    → {destino.name}")
        if args.aplicar:
            arquivo.rename(destino)
        ok += 1

    print(f"\n{ok} arquivo(s) {'renomeado(s)' if args.aplicar else 'seriam renomeados'}"
          f" | {sem_par} sem correspondência")
    if not args.aplicar and ok:
        print("Confira a lista acima e rode de novo com --aplicar")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
