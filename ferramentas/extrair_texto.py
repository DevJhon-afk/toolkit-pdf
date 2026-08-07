# -*- coding: utf-8 -*-
"""
Extrai o texto de vários PDFs de uma vez.

Três formatos de saída:
    --saida txt    um .txt por PDF (padrão)
    --saida excel  uma planilha com uma linha por página
    --saida busca  não salva nada; só mostra os PDFs que contêm um termo

Uso:
    python extrair_texto.py PASTA
    python extrair_texto.py PASTA --saida excel --arquivo resultado.xlsx
    python extrair_texto.py PASTA --saida busca --termo "contrato"
    python extrair_texto.py arquivo.pdf --paginas 1-3
"""

import argparse
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def ler_pdf(caminho, paginas=None):
    """Devolve [(numero_da_pagina, texto), ...]. Usa pdfplumber; cai para PyMuPDF."""
    try:
        import pdfplumber
        with pdfplumber.open(caminho) as pdf:
            total = len(pdf.pages)
            alvo = paginas or range(1, total + 1)
            return [(n, pdf.pages[n - 1].extract_text() or "")
                    for n in alvo if 1 <= n <= total]
    except ImportError:
        import fitz
        doc = fitz.open(caminho)
        alvo = paginas or range(1, doc.page_count + 1)
        return [(n, doc[n - 1].get_text()) for n in alvo if 1 <= n <= doc.page_count]


def faixa_de_paginas(texto):
    """'1-3,7' -> [1, 2, 3, 7]"""
    if not texto:
        return None
    paginas = []
    for parte in texto.split(","):
        parte = parte.strip()
        if "-" in parte:
            ini, fim = parte.split("-")
            paginas.extend(range(int(ini), int(fim) + 1))
        elif parte:
            paginas.append(int(parte))
    return sorted(set(paginas))


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("origem", type=Path, help="pasta com PDFs ou um PDF único")
    p.add_argument("--saida", choices=["txt", "excel", "busca"], default="txt")
    p.add_argument("--arquivo", type=Path, default=Path("texto_extraido.xlsx"),
                   help="planilha de destino quando --saida excel")
    p.add_argument("--termo", help="termo procurado quando --saida busca")
    p.add_argument("--paginas", help="páginas a ler, ex.: 1-3,7 (padrão: todas)")
    args = p.parse_args()

    if args.saida == "busca" and not args.termo:
        print("✗ --saida busca exige --termo")
        return 1

    pdfs = ([args.origem] if args.origem.is_file()
            else sorted(args.origem.glob("*.pdf")))
    if not pdfs:
        print(f"✗ nenhum PDF encontrado em {args.origem}")
        return 1

    paginas = faixa_de_paginas(args.paginas)
    print(f"\n{len(pdfs)} PDF(s) encontrado(s)\n")
    linhas = []
    encontrados = 0

    for pdf in pdfs:
        try:
            conteudo = ler_pdf(pdf, paginas)
        except Exception as e:
            print(f"  ✗ {pdf.name}: {e}")
            continue

        if args.saida == "busca":
            alvo = args.termo.lower()
            achou = [n for n, t in conteudo if alvo in (t or "").lower()]
            if achou:
                encontrados += 1
                print(f"  ✓ {pdf.name} — páginas {', '.join(map(str, achou))}")
            continue

        if args.saida == "txt":
            destino = pdf.with_suffix(".txt")
            destino.write_text("\n\n".join(t for _, t in conteudo), encoding="utf-8")
            paginas_lidas = len(conteudo)
            print(f"  ✓ {pdf.name} → {destino.name} ({paginas_lidas} páginas)")
        else:
            for n, texto in conteudo:
                linhas.append({
                    "arquivo": pdf.name,
                    "pagina": n,
                    "caracteres": len(texto or ""),
                    "texto": re.sub(r"\s+", " ", texto or "").strip(),
                })

    if args.saida == "excel" and linhas:
        import pandas as pd
        pd.DataFrame(linhas).to_excel(args.arquivo, index=False)
        print(f"\n✓ {len(linhas)} páginas gravadas em {args.arquivo}")
    elif args.saida == "busca":
        print(f"\n{encontrados} PDF(s) contêm \"{args.termo}\"")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
