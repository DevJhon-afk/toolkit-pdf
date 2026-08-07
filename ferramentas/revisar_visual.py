# -*- coding: utf-8 -*-
"""
Revisao visual em lote: passa todos os PDFs de uma pasta na tela, sozinho.

Serve para conferir rapidamente um pacote grande antes de entregar - da para
bater o olho em dezenas de arquivos sem abrir um por um.

Uso:
    python revisar_visual.py PASTA
    python revisar_visual.py PASTA --intervalo 1000

Controles:
    P    pausar / retomar
    +    acelerar
    -    desacelerar
    Esc  sair
"""

import os
import glob
import tkinter as tk
from tkinter import messagebox
from io import BytesIO

try:
    import fitz  # PyMuPDF
except ImportError:
    raise SystemExit("Instale o PyMuPDF:  pip install pymupdf")

try:
    from PIL import Image, ImageTk
except ImportError:
    raise SystemExit("Instale o Pillow:  pip install pillow")


# ===== CONFIG =====
PASTA = None  # vem da linha de comando
INTERVALO_MS_INICIAL = 2000   # tempo entre páginas (milissegundos)
JANELA_LARGURA = 1024
JANELA_ALTURA = 768
INTERVALO_MIN_MS = 250
PASSO_VELOCIDADE_MS = 250
# ==================


class PDFAutoViewer:
    def __init__(self, pasta):
        self.pasta = pasta
        self.pdf_paths = sorted(glob.glob(os.path.join(self.pasta, "*.pdf")))
        if not self.pdf_paths:
            raise FileNotFoundError(f"Nenhum PDF encontrado em:\n{self.pasta}")

        # Estado
        self.idx_pdf = 0
        self.doc = None
        self.page_count = 0
        self.page_index = 0
        self.tk_img = None

        self.intervalo_ms = INTERVALO_MS_INICIAL
        self.rodando = True       # auto-play já começa ligado
        self.timer_job = None
        self.resize_job = None

        # TK
        self.root = tk.Tk()
        self.root.title("Visualizador Automático de PDFs — P: Pausa/Play | +/-: Velocidade | Esc: Sair")
        self.root.geometry(f"{JANELA_LARGURA}x{JANELA_ALTURA}")

        self.info = tk.StringVar()
        self.info_label = tk.Label(self.root, textvariable=self.info, anchor="w")
        self.info_label.pack(fill="x")

        self.canvas = tk.Canvas(self.root, bg="#202020", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        # Atalhos
        self.root.bind("<Escape>", lambda e: self.quit())
        self.root.bind("<Key-p>", lambda e: self.toggle_pause())
        self.root.bind("<Key-P>", lambda e: self.toggle_pause())
        self.root.bind("<Key-plus>", lambda e: self.mais_rapido())
        self.root.bind("<Key-KP_Add>", lambda e: self.mais_rapido())   # teclado numérico
        self.root.bind("<Key-minus>", lambda e: self.mais_lento())
        self.root.bind("<Key-KP_Subtract>", lambda e: self.mais_lento())

        # Redesenho sob resize (debounce)
        self.canvas.bind("<Configure>", self.on_resize)

        # Início
        self.open_pdf(self.idx_pdf)
        self.show_page()  # renderiza a primeira página
        self.agendar_proxima()  # já agenda o avanço automático

        self.root.mainloop()

    # ---------- Core ----------
    def open_pdf(self, idx):
        if hasattr(self, "doc") and self.doc is not None:
            try:
                self.doc.close()
            except Exception:
                pass
        caminho = self.pdf_paths[idx]
        self.doc = fitz.open(caminho)
        self.page_count = self.doc.page_count
        self.page_index = 0
        self.update_info()

    def update_info(self):
        nome = os.path.basename(self.pdf_paths[self.idx_pdf])
        status = "RODANDO" if self.rodando else "PAUSADO"
        self.info.set(
            f"Arquivo {self.idx_pdf+1}/{len(self.pdf_paths)}: {nome}  |  "
            f"Página {self.page_index+1}/{self.page_count}  |  "
            f"Intervalo: {self.intervalo_ms} ms  |  {status}"
        )

    def on_resize(self, event):
        if self.resize_job:
            self.root.after_cancel(self.resize_job)
        self.resize_job = self.root.after(120, self.show_page)

    def show_page(self):
        if not self.doc:
            return
        try:
            page = self.doc.load_page(self.page_index)
        except Exception as e:
            messagebox.showerror("Erro", f"Falha ao carregar página: {e}")
            return

        cw = max(self.canvas.winfo_width(), 100)
        ch = max(self.canvas.winfo_height(), 100)

        rect = page.rect
        pw, ph = rect.width, rect.height
        if pw <= 0 or ph <= 0:
            pw, ph = 1, 1

        scale = min(cw / pw, ch / ph)
        if scale <= 0:
            scale = 1.0

        mat = fitz.Matrix(scale, scale)
        pix = page.get_pixmap(matrix=mat, alpha=False)

        image = Image.open(BytesIO(pix.tobytes("png")))
        self.tk_img = ImageTk.PhotoImage(image)
        self.canvas.delete("all")
        x = (cw - image.width) // 2
        y = (ch - image.height) // 2
        self.canvas.create_image(x, y, anchor="nw", image=self.tk_img)

        self.update_info()

    def agendar_proxima(self):
        if self.timer_job:
            self.root.after_cancel(self.timer_job)
            self.timer_job = None
        if self.rodando:
            self.timer_job = self.root.after(self.intervalo_ms, self.next_step)

    def next_step(self):
        # Avança para a próxima página; se acabar, abre o próximo PDF
        if self.page_index + 1 < self.page_count:
            self.page_index += 1
            self.show_page()
            self.agendar_proxima()
        else:
            if self.idx_pdf + 1 < len(self.pdf_paths):
                self.idx_pdf += 1
                self.open_pdf(self.idx_pdf)
                self.show_page()
                self.agendar_proxima()
            else:
                self.rodando = False
                self.update_info()
                messagebox.showinfo("Fim", "Todos os PDFs foram exibidos.")
                # opcional: fechar automaticamente
                self.quit()

    # ---------- Controles ----------
    def toggle_pause(self):
        self.rodando = not self.rodando
        self.update_info()
        if self.rodando:
            self.agendar_proxima()
        else:
            if self.timer_job:
                self.root.after_cancel(self.timer_job)
                self.timer_job = None

    def mais_rapido(self):
        self.intervalo_ms = max(INTERVALO_MIN_MS, self.intervalo_ms - PASSO_VELOCIDADE_MS)
        self.update_info()
        if self.rodando:
            self.agendar_proxima()

    def mais_lento(self):
        self.intervalo_ms += PASSO_VELOCIDADE_MS
        self.update_info()
        if self.rodando:
            self.agendar_proxima()

    def quit(self):
        try:
            if self.doc is not None:
                self.doc.close()
        except Exception:
            pass
        self.root.destroy()


def main():
    import argparse
    from pathlib import Path

    global INTERVALO_MS_INICIAL

    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pasta", type=Path, help="pasta com os PDFs")
    p.add_argument("--intervalo", type=int, default=INTERVALO_MS_INICIAL,
                   help="milissegundos por pagina")
    args = p.parse_args()

    if not args.pasta.is_dir():
        raise SystemExit("pasta nao encontrada: %s" % args.pasta)

    INTERVALO_MS_INICIAL = args.intervalo
    PDFAutoViewer(str(args.pasta)).run()


if __name__ == "__main__":
    main()
