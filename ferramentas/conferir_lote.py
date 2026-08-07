# -*- coding: utf-8 -*-
"""
Confere se um lote de arquivos está completo e íntegro antes de entregar.

Responde três perguntas que sempre aparecem na hora de mandar um pacote:
    1. Está faltando algum arquivo? (compara a pasta com uma lista/planilha)
    2. Sobrou arquivo que não deveria estar aí?
    3. Algum PDF está corrompido, vazio ou sem texto (só imagem)?

Uso:
    python conferir_lote.py PASTA --lista planilha.xlsx --coluna B
    python conferir_lote.py PASTA --integridade
    python conferir_lote.py PASTA --lista nomes.txt --integridade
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


def ler_lista(caminho, coluna, linha_inicial, aba):
    """Aceita .xlsx (uma coluna) ou .txt (um nome por linha)."""
    caminho = Path(caminho)
    if caminho.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        wb = load_workbook(caminho, data_only=True)
        ws = wb[aba] if aba else wb.active
        return [ws[f"{coluna}{n}"].value
                for n in range(linha_inicial, ws.max_row + 1)
                if ws[f"{coluna}{n}"].value]
    return [l.strip() for l in caminho.read_text(encoding="utf-8").splitlines()
            if l.strip()]


def diagnosticar_pdf(caminho):
    """Devolve (ok, mensagem)."""
    if caminho.stat().st_size == 0:
        return False, "arquivo vazio (0 bytes)"
    try:
        import fitz
        doc = fitz.open(caminho)
        if doc.page_count == 0:
            return False, "sem páginas"
        com_texto = sum(1 for p in doc if p.get_text().strip())
        if com_texto == 0:
            return False, f"nenhuma página com texto ({doc.page_count} pág. — provável PDF só de imagem)"
        if com_texto < doc.page_count:
            return True, f"{doc.page_count - com_texto} de {doc.page_count} páginas sem texto"
        return True, f"{doc.page_count} páginas"
    except ImportError:
        return True, "instale pymupdf para checar o conteúdo"
    except Exception as e:
        return False, f"não abriu: {e}"


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pasta", type=Path)
    p.add_argument("--lista", type=Path, help="planilha .xlsx ou .txt com os nomes esperados")
    p.add_argument("--coluna", default="A", help="coluna da planilha (padrão: A)")
    p.add_argument("--aba", default=None)
    p.add_argument("--linha-inicial", type=int, default=2)
    p.add_argument("--ext", default=".pdf")
    p.add_argument("--integridade", action="store_true",
                   help="abre cada PDF e avisa se está vazio, corrompido ou sem texto")
    p.add_argument("--manter-uf", action="store_true")
    args = p.parse_args()

    if not args.pasta.is_dir():
        print(f"✗ pasta não encontrada: {args.pasta}")
        return 1

    ext = args.ext if args.ext.startswith(".") else f".{args.ext}"
    arquivos = sorted(a for a in args.pasta.iterdir()
                      if a.is_file() and a.suffix.lower() == ext.lower())
    print(f"\npasta: {args.pasta}\n{len(arquivos)} arquivo(s) {ext}\n")

    problemas = 0

    if args.lista:
        esperados = ler_lista(args.lista, args.coluna.upper(),
                              args.linha_inicial, args.aba)
        mapa = {normalizar(a.stem, not args.manter_uf): a for a in arquivos}
        chaves_esperadas = {normalizar(e, not args.manter_uf): e for e in esperados}

        faltando = [orig for ch, orig in chaves_esperadas.items() if ch not in mapa]
        sobrando = [a.name for ch, a in mapa.items() if ch not in chaves_esperadas]

        print(f"esperados na lista: {len(chaves_esperadas)}")
        if faltando:
            problemas += len(faltando)
            print(f"\n✗ FALTANDO ({len(faltando)}):")
            for f in sorted(faltando):
                print(f"    {f}")
        else:
            print("\n✓ nenhum arquivo faltando")

        if sobrando:
            print(f"\n⚠ SOBRANDO — não estão na lista ({len(sobrando)}):")
            for s in sorted(sobrando):
                print(f"    {s}")

    if args.integridade:
        print("\n--- integridade dos arquivos ---")
        ruins = []
        for a in arquivos:
            ok, msg = diagnosticar_pdf(a)
            if not ok:
                ruins.append((a.name, msg))
            elif "sem texto" in msg:
                print(f"  ⚠ {a.name}: {msg}")
        if ruins:
            problemas += len(ruins)
            print(f"\n✗ COM PROBLEMA ({len(ruins)}):")
            for nome, msg in ruins:
                print(f"    {nome}: {msg}")
        else:
            print("  ✓ todos abriram normalmente")

    print(f"\n{'✓ lote pronto para entrega' if problemas == 0 else f'✗ {problemas} problema(s) — revise antes de enviar'}")
    return 0 if problemas == 0 else 2


if __name__ == "__main__":
    raise SystemExit(main())
