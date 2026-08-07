# 📄 Toolkit PDF

Quatro ferramentas de linha de comando para as tarefas chatas com PDF que
aparecem em qualquer escritório: extrair texto em lote, renomear pacotes de
arquivos por planilha, limpar nomes bagunçados por assinador digital e conferir
se um lote está completo antes de entregar.

Nasceram de uso real — cada uma resolve um problema que apareceu de verdade,
com dezenas ou centenas de arquivos por vez.

---

## 🧰 As ferramentas

| Ferramenta | Resolve |
|---|---|
| [`extrair_texto.py`](ferramentas/extrair_texto.py) | Ler o conteúdo de muitos PDFs de uma vez — para texto, planilha ou busca |
| [`renomear_por_planilha.py`](ferramentas/renomear_por_planilha.py) | Renomear um pacote de arquivos usando uma planilha como índice |
| [`limpar_nomes.py`](ferramentas/limpar_nomes.py) | Desfazer o estrago que assinadores digitais fazem nos nomes |
| [`conferir_lote.py`](ferramentas/conferir_lote.py) | Descobrir o que está faltando, sobrando ou corrompido antes de entregar |
| [`revisar_visual.py`](ferramentas/revisar_visual.py) | Passar os PDFs na tela automaticamente para conferência rápida |

---

## 🚀 Instalação

```bash
git clone https://github.com/DevJhon-afk/toolkit-pdf.git
cd toolkit-pdf
python -m pip install -r requirements.txt
```

Precisa de Python 3.9 ou superior.

---

## 📖 Como usar

### Extrair texto de vários PDFs

```bash
# um .txt para cada PDF da pasta
python ferramentas/extrair_texto.py ./contratos

# uma planilha com uma linha por página (ótimo para depois filtrar no Excel)
python ferramentas/extrair_texto.py ./contratos --saida excel --arquivo saida.xlsx

# procurar um termo dentro de centenas de PDFs sem abrir nenhum
python ferramentas/extrair_texto.py ./contratos --saida busca --termo "rescisão"

# só algumas páginas
python ferramentas/extrair_texto.py relatorio.pdf --paginas 1-3,7
```

### Renomear um pacote usando planilha

Você recebeu 80 PDFs nomeados por município e precisa entregá-los nomeados pelo
número do processo, que está numa planilha:

```bash
# coluna B tem o nome atual (município), coluna A tem o nome novo (processo)
python ferramentas/renomear_por_planilha.py ./pdfs indice.xlsx --de B --para A

# gostou do resultado? aplique
python ferramentas/renomear_por_planilha.py ./pdfs indice.xlsx --de B --para A --aplicar

# com prefixo e sufixo no nome final
python ferramentas/renomear_por_planilha.py ./pdfs indice.xlsx --de B --para A \
    --prefixo "PROC." --sufixo " - assinado"
```

A comparação ignora acento, maiúscula/minúscula e sufixo de estado — então
`Cabreúva SP.pdf` casa com `CABREUVA` na planilha.

### Limpar nomes depois da assinatura digital

```bash
# "SAO_JOSE_DOS_CAMPOS_SP_assinado.pdf"  →  "SAO JOSE DOS CAMPOS SP.pdf"
python ferramentas/limpar_nomes.py ./assinados
python ferramentas/limpar_nomes.py ./assinados --aplicar
```

### Conferir o lote antes de entregar

```bash
# está faltando ou sobrando algum arquivo em relação à lista?
python ferramentas/conferir_lote.py ./entrega --lista clientes.xlsx --coluna B

# algum PDF está vazio, corrompido ou é só imagem (sem texto)?
python ferramentas/conferir_lote.py ./entrega --integridade

# os dois de uma vez
python ferramentas/conferir_lote.py ./entrega --lista clientes.xlsx --integridade
```

Sai com código de erro quando encontra problema — dá para usar em script de
automação ou pipeline.

### Revisão visual rápida

```bash
python ferramentas/revisar_visual.py ./entrega --intervalo 1500
```

Abre uma janela que passa página por página sozinha, de todos os PDFs da pasta.
`P` pausa, `+` e `-` mudam a velocidade, `Esc` sai.

---

## 🛡️ Simulação antes de renomear

As duas ferramentas que renomeiam arquivos (`renomear_por_planilha` e
`limpar_nomes`) **só simulam por padrão**: mostram exatamente o que fariam e não
tocam em nada. Renomear de verdade exige o `--aplicar` explícito.

É proposital. Renomeação em lote é irreversível na prática — quando você percebe
que a regra estava errada, os nomes originais já se foram.

Elas também **nunca sobrescrevem** um arquivo existente: em caso de conflito,
avisam e pulam.

---

## 💡 Detalhes que evitam dor de cabeça

| Situação | Como é tratado |
|---|---|
| Nomes com acento diferente (`Cabreúva` vs `Cabreuva`) | Normalização Unicode antes de comparar — o mesmo nome escrito de dois jeitos casa |
| Sufixo de estado no nome do arquivo | Ignorado por padrão na comparação (`ARARAS SP` casa com `ARARAS`); use `--manter-uf` para desligar |
| PDF que é só imagem escaneada | `conferir_lote --integridade` avisa que não há texto extraível |
| Caractere proibido no nome do arquivo | Substituído automaticamente ao renomear |
| Terminal do Windows quebrando acentos | Saída reconfigurada para UTF-8 nas ferramentas |

---

## 🛠️ Tecnologias

`Python` · `pdfplumber` · `PyMuPDF` · `openpyxl` · `pandas` · `Pillow` · `Tkinter`

## 📄 Licença

MIT — use, adapte e melhore à vontade.

---

## 📬 Contato

Dúvidas sobre o projeto ou quer trocar ideia sobre automação?

**WhatsApp:** [+55 11 97876-4856](https://wa.me/5511978764856)
**LinkedIn:** [joaomarcossilva-](https://www.linkedin.com/in/joaomarcossilva-/)

<sub>Feito por **João Marcos Botelho** — Analista de Dados e Automação</sub>
