# Análise visual espaço-temporal da cobertura vacinal e da incidência de sarampo no Brasil

Apresentação final da disciplina Análise Visual de Dados (PPGCC/UNESP, 2026), por Breno Ortiz Nalin,
Ígor José Rodrigues e Lucas Gaspar Stumpf.

Slides em [Quarto](https://quarto.org/) com reveal.js e gráficos interativos em Plotly, com dados do SI-PNI,
SINAN, SINASC e IBGE (2007 a 2026).

- Apresentação: <https://igorjr19.github.io/apresentacao-sarampo/>
- Pipeline de dados: <https://github.com/Igorjr19/pipeline-sarampo>
- Dataset completo (Kaggle): <https://www.kaggle.com/datasets/gorjosrodrigues/sarampo-vacinacao-brasil>

## Como gerar

`data/gold/` traz as tabelas da camada gold que os gráficos leem, copiadas do
[pipeline-sarampo](https://github.com/Igorjr19/pipeline-sarampo). Para usar outra cópia da gold, aponte a
variável de ambiente `SARAMPO_GOLD` para ela.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
quarto render apresentacao.qmd    # gera apresentacao.html
quarto preview apresentacao.qmd   # visualização com recarga automática
```

A cada push na branch `main`, o workflow `.github/workflows/pages.yml` gera a apresentação e a publica no
GitHub Pages.

## Organização

- `apresentacao.qmd`: cabeçalho (formato e tema) e a ordem das seções.
- `secoes/`: um arquivo por seção, incluído com `{{< include >}}`. Os resultados estão divididos em quatro
  partes: `_04a` panorama, `_04c` cobertura e casos, `_04b` surto de 2018-2022 e `_04d` 2025 e 2026.
- `graficos/`: código das figuras. `tema.py` concentra paleta, classes de cor, layout e malhas;
  `historico.py`, `municipios.py`, `surto.py`, `mapa_uf.py` (com `mapa_uf.js`), `vacinacao.py` e
  `atualidade.py` montam os gráficos de cada seção.
- `estilo.scss`: ajustes de estilo sobre o tema padrão do reveal.js.
- `data/gold/`: tabelas da camada gold usadas nos gráficos.
