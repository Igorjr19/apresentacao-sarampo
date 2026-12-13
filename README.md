# Análise visual espaço-temporal da cobertura vacinal e da incidência de sarampo no Brasil

Apresentação final da disciplina Análise Visual de Dados (PPGCC/UNESP, 2026), por Breno Ortiz Nalin,
Ígor José Rodrigues e Lucas Gaspar Stumpf.

Slides em [Quarto](https://quarto.org/) com reveal.js e gráficos interativos em Plotly, com dados do SI-PNI,
SINAN, SINASC e IBGE (2007 a 2026).

## Como gerar

Os gráficos leem a camada gold do pipeline do projeto, que não está neste repositório. Coloque-a em
`data/gold/` na raiz (ou aponte a variável de ambiente `SARAMPO_GOLD` para ela).

```bash
python -m venv .venv && source .venv/bin/activate
pip install pandas pyarrow plotly jupyter
quarto render apresentacao.qmd    # gera apresentacao.html
quarto preview apresentacao.qmd   # visualização com recarga automática
```

## Organização

- `apresentacao.qmd`: cabeçalho (formato e tema) e a ordem das seções.
- `secoes/`: um arquivo por seção, incluído com `{{< include >}}`. Os resultados estão divididos em quatro
  partes: `_04a` panorama, `_04c` cobertura e casos, `_04b` surto de 2018-2022 e `_04d` 2025 e 2026.
- `graficos/`: código das figuras. `tema.py` concentra paleta, classes de cor, layout e malhas;
  `historico.py`, `municipios.py`, `surto.py`, `mapa_uf.py` (com `mapa_uf.js`), `vacinacao.py` e
  `atualidade.py` montam os gráficos de cada seção.
- `estilo.scss`: ajustes de estilo sobre o tema padrão do reveal.js.
