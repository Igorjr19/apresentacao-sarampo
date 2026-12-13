"""Visões por município: mapa bivariado (cobertura × incidência), superfície 3D e projeção PCA das trajetórias.

Todos a partir de gold_integrada_municipio_ano (cobertura D1 anual, casos e incidência por município).
"""
import json
from functools import lru_cache

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from tema import (GOLD, META, RAMPA_VIOLETA, TEXTO, TEXTO_2, br, escala_discreta, layout, malha_uf, para_d3,
                  poligonos)


ANOS = (2008, 2026)

# ---------------------------------------------------------------- dados e malha
@lru_cache(maxsize=1)
def dados_municipios() -> pd.DataFrame:
    m = pd.read_parquet(GOLD / "integrada" / "gold_integrada_municipio_ano.parquet")
    nomes = pd.read_csv(GOLD / "vacinacao" / "dim_municipios.csv", dtype=str)
    m["municipio"] = m["codigo_municipio"].map(dict(zip(nomes.iloc[:, 0], nomes.iloc[:, 1].str.title())))
    return m


def _simplificar(anel, casas=2):
    pts = [(round(x, casas), round(y, casas)) for x, y in anel]
    saida = [pts[0]]
    for p in pts[1:]:
        if p != saida[-1]:
            saida.append(p)
    if len(saida) < 4:
        return None
    if saida[0] != saida[-1]:
        saida.append(saida[0])
    return [list(p) for p in saida]


@lru_cache(maxsize=1)
def malha_municipios_json() -> str:
    """GeoJSON dos municípios simplificado (2 casas decimais, ~1 km), com id = código de 6 dígitos."""
    g = json.loads((GOLD / "ibge" / "municipios.json").read_text(encoding="utf-8"))
    feats = []
    for f in g["features"]:
        polys = []
        for p in poligonos(f["geometry"]):
            aneis = [a for a in (_simplificar(anel) for anel in p) if a]
            if aneis:
                polys.append(aneis)
        if not polys:
            # município pequeno demais para 2 casas decimais (ex.: Taboão da Serra): usa 3 casas para não sumir do mapa
            polys = [[a for a in (_simplificar(anel, casas=3) for anel in p) if a] for p in poligonos(f["geometry"])]
            polys = [p for p in polys if p]
        if not polys:
            continue
        geom = {"type": "MultiPolygon", "coordinates": polys}
        para_d3(geom)
        feats.append({"type": "Feature", "id": f["properties"]["codarea"][:6], "properties": {}, "geometry": geom})
    return json.dumps({"type": "FeatureCollection", "features": feats}, separators=(",", ":"))


# ---------------------------------------------------------------- mapa bivariado
# Cobertura (linhas) × incidência no ano (colunas), 3 classes cada. Cortes fixos, os mesmos das outras escalas:
# cobertura = meta de 95% e 80% (classes do mapa de calor); incidência = zero e 5 por 100 mil (classes do mapa de
# incidência). A cor mistura o laranja (cobertura abaixo da meta) com o violeta (incidência). Sem casos, os tons são
# claros, para que os municípios com casos chamem a atenção.
CORTE_COB, CORTE_INC = 80.0, 5.0
BIVARIADA = [  # [classe de cobertura][classe de incidência]
    ["#f1f0eb", RAMPA_VIOLETA[1], RAMPA_VIOLETA[3]],
    ["#f8e6da", "#c8a6c4", "#6e3f8c"],
    ["#f2c9b0", "#b2567a", "#3d1648"],
]


def _classe_bivariada(cob, inc):
    c = np.where(np.isnan(cob), np.nan, np.where(cob >= META, 0, np.where(cob >= CORTE_COB, 1, 2)))
    i = np.where(inc >= CORTE_INC, 2, np.where(inc > 0, 1, 0))
    return np.where(np.isnan(c), np.nan, c * 3 + i)


def mapa_bivariado(ano_inicial=2019) -> go.Figure:
    """Mapa bivariado dos municípios com barra de anos. A legenda 3 × 3 traz, em cada quadrado, quantos municípios
    estão naquela combinação no ano mostrado (atualiza com a barra)."""
    m = dados_municipios()
    m = m[m["ano"].between(*ANOS)]
    cob_rot = ["≥ 95%", f"{br(CORTE_COB, 0)}-95%", f"< {br(CORTE_COB, 0)}%"]
    inc_rot = ["0", f"> 0 a {br(CORTE_INC, 0)}", f"≥ {br(CORTE_INC, 0)}"]
    geo = json.loads(malha_municipios_json())
    ids = [f["id"] for f in geo["features"]]
    anos = list(range(ANOS[0], ANOS[1] + 1))
    cores9 = [BIVARIADA[c][i] for c in range(3) for i in range(3)]

    base = m.drop_duplicates("codigo_municipio").set_index("codigo_municipio").reindex(ids)
    nomes = [f"<b>{n}</b> ({u})" for n, u in zip(base["municipio"].fillna("-"), base["uf"].fillna("-"))]

    def estado(a):
        d = m[m["ano"] == a].set_index("codigo_municipio").reindex(ids)
        cob = d["cobertura_d1_percentual"].to_numpy(dtype=float)
        inc = d["incidencia_100mil"].fillna(0).to_numpy(dtype=float)
        k = _classe_bivariada(cob, inc)
        cd = np.c_[np.round(cob, 1), d["casos_confirmados"].fillna(0).astype(int), np.round(inc, 1)]
        contagem = [int(np.sum(k == j)) for j in range(9)]
        return k + 0.5, cd, contagem

    # legenda 3 × 3 desenhada como um heatmap no próprio eixo: quadrados, contagens e rótulos ficam sempre alinhados
    def legenda(contagem):
        zl = [[c * 3 + i + 0.5 for i in range(3)] for c in range(3)]
        tl = [[br(contagem[c * 3 + i], 0) for i in range(3)] for c in range(3)]
        return zl, tl

    z0, c0, n0 = estado(ano_inicial)
    fig = go.Figure(go.Choropleth(
        geojson=geo, locations=ids, z=z0, zmin=0, zmax=9, colorscale=escala_discreta(cores9), showscale=False,
        text=nomes, customdata=c0, marker_line_width=0,
        hovertemplate="%{text}<br>D1: %{customdata[0]}%<br>%{customdata[1]} casos "
                      "(%{customdata[2]} por 100 mil)<extra></extra>"))
    # contorno das UFs por cima
    fig.add_choropleth(geojson=malha_uf(), locations=[f["id"] for f in malha_uf()["features"]], z=[0] * 27,
                       colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]], showscale=False,
                       marker_line_color="#9a9893", marker_line_width=0.8, hoverinfo="skip")
    zl0, tl0 = legenda(n0)
    fig.add_heatmap(z=zl0, x=inc_rot, y=cob_rot, text=tl0, texttemplate="%{text}", zmin=0, zmax=9,
                    colorscale=escala_discreta(cores9), showscale=False, xgap=2, ygap=2, hoverinfo="skip",
                    textfont=dict(size=14), xaxis="x", yaxis="y")
    fig.update_geos(fitbounds="locations", visible=False, domain=dict(x=[0, 0.7], y=[0.05, 1]))
    fig.update_layout(
        xaxis=dict(domain=[0.72, 0.92], anchor="y", side="bottom", showline=False, ticks="", tickfont=dict(size=13),
                   title=dict(text="incidência no ano<br>(casos por 100 mil)", font=dict(size=13, color=TEXTO_2))),
        yaxis=dict(domain=[0.3, 0.72], anchor="x", side="right", autorange="reversed", showline=False, ticks="",
                   tickfont=dict(size=13), showgrid=False,
                   title=dict(text="cobertura D1", font=dict(size=13, color=TEXTO_2))))
    titulo = [dict(x=0.82, y=0.74, xref="paper", yref="paper", showarrow=False, yanchor="bottom",
                   text="número de municípios", font=dict(size=12, color=TEXTO_2))]

    passos = []
    for a in anos:
        z, cd, n = estado(a)
        zl, tl = legenda(n)
        passos.append(dict(label=str(a), method="update",
                           args=[{"z": [z, zl], "customdata": [cd, None], "text": [nomes, tl]}, {}, [0, 2]]))
    layout(fig, altura=560, margin=dict(l=0, r=0, t=10, b=85), annotations=titulo,
           sliders=[dict(active=anos.index(ano_inicial), steps=passos, x=0.05, len=0.9, y=0, pad=dict(t=5),
                         currentvalue=dict(prefix="ano: ", font=dict(size=15, color=TEXTO)),
                         font=dict(size=12, color=TEXTO_2))])
    return fig


TETO = 150  # cobertura acima disso é cortada (municípios pequenos têm valores extremos)


# ---------------------------------------------------------------- PCA das trajetórias
