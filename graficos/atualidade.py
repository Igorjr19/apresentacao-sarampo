"""2025 e 2026: focos recentes em pequenos múltiplos (casos por semana e cobertura local)."""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from tema import AZUL, GOLD, META, RAMPA_AZUL, TEXTO_2, VIOLETA, layout, ufs_meta

ANOS = (2025, 2026)


def casos_recentes() -> pd.DataFrame:
    """Casos confirmados de 2025-2026, um por linha, com município (residência, senão notificação)."""
    g = pd.read_parquet(GOLD / "sinan" / "gold_sinan_notificacoes.parquet")
    c = g[(g["classificacao_final"] == 1) & g["ano_notificacao"].isin(ANOS)].copy()
    c["codigo_municipio"] = c["municipio_residencia"].fillna(c["municipio_notificacao"]).astype("string")
    c["codigo_uf"] = c["uf_residencia"].fillna(c["uf_notificacao"]).astype("string")
    c["vacinal"] = c["historico_vacinal"].map({1: "vacinado", 2: "não vacinado", 9: "ignorado"}).fillna("ignorado")
    c["ano_mes"] = c["data_notificacao"].dt.strftime("%Y-%m")
    return c


# ---------------------------------------------------------------- glifos dos casos
# Forma = faixa etária; preenchimento = histórico vacinal; contorno escuro grosso = hospitalizado;
# ponto central ("-dot") = caso não autóctone do município de residência (TPAUTOCTO = 2; não quer dizer
# importado do exterior, que depende do país provável de infecção, ainda fora da gold).
FORMA_IDADE = {"< 1 ano": "circle", "1-4": "square", "5-14": "diamond", "15-39": "triangle-up", "40+": "star"}
RACA = {1: "branca", 2: "preta", 3: "amarela", 4: "parda", 5: "indígena"}


def _atributos(c: pd.DataFrame) -> pd.DataFrame:
    c = c.copy()
    c["faixa"] = pd.cut(c["idade_anos"], [-0.1, 0.999, 4.999, 14.999, 39.999, 200], labels=list(FORMA_IDADE))
    c["raca"] = c["raca_cor"].map(RACA).fillna("ignorada")
    c["hosp"] = c["hospitalizado"].eq(1).fillna(False).astype(bool)
    c["importado"] = c["caso_autoctone"].eq(2).fillna(False).astype(bool)
    c["origem"] = c["caso_autoctone"].map({1: "autóctone do município", 2: "não autóctone do município"}).fillna("indeterminado")
    c["sexo_txt"] = c["sexo"].map({"M": "masculino", "F": "feminino"}).fillna("ignorado")
    return c


# ---------------------------------------------------------------- ícones por raça/cor e idade

# ---------------------------------------------------------------- focos recentes
def focos_recentes(minimo=5) -> go.Figure:
    """Pequenos múltiplos, um por UF com pelo menos `minimo` casos em 2025-2026:
    casos por semana (cima) e cobertura D1 dos municípios com casos × UF (baixo, base nominal)."""
    c = casos_recentes()
    meta = ufs_meta().set_index("codigo_uf")
    tot = c.groupby("codigo_uf").size()
    focos = tot[tot >= minimo].sort_values(ascending=False).index.tolist()
    nom = pd.read_parquet(GOLD / "demografia" / "gold_cobertura_nominal_municipio_ano.parquet")
    nom_uf = pd.read_parquet(GOLD / "demografia" / "gold_cobertura_nominal_uf_ano.parquet")
    anos_cob = list(range(2023, 2027))  # só a base nominal + SINASC; 2020-2022 da série usa o TabNet

    fig = make_subplots(rows=2, cols=len(focos), shared_xaxes=False, vertical_spacing=0.2, horizontal_spacing=0.06,
                        row_heights=[0.55, 0.45],
                        subplot_titles=[f"{meta.loc[u, 'nome_uf']}: {tot[u]} casos" for u in focos]
                        + ["cobertura D1 (%)"] * len(focos))
    for j, u in enumerate(focos, start=1):
        g = c[c["codigo_uf"] == u]
        semana = (g["data_notificacao"] - pd.to_timedelta((g["data_notificacao"].dt.dayofweek + 1) % 7, unit="D"))
        s = semana.dt.normalize().value_counts().sort_index()
        fig.add_bar(x=s.index, y=s.values, marker_color=VIOLETA, showlegend=False, width=6 * 86400000,
                    hovertemplate="semana de %{x|%d/%m/%Y}: %{y} casos<extra></extra>", row=1, col=j)
        fig.update_xaxes(range=[pd.Timestamp("2025-01-01"), pd.Timestamp("2026-10-01")], dtick="M6",
                         tickformat="%m/%Y", tickfont=dict(size=12), row=1, col=j)
        # contagens inteiras: com poucos casos o passo automático cai para 0,5 e repete rótulos ("2, 2, 1, 1")
        fig.update_yaxes(tickformat="d", rangemode="tozero", dtick=1 if s.max() <= 6 else 2, row=1, col=j)
        mun = g["codigo_municipio"].unique()
        m = nom[nom["codigo_municipio"].isin(mun)].groupby("ano")[["doses_d1", "populacao_alvo"]].sum()
        cob_mun = (100 * m["doses_d1"] / m["populacao_alvo"]).reindex(anos_cob)
        cob_uf = nom_uf[nom_uf["codigo_uf"] == u].set_index("ano")["cobertura_d1_percentual"].reindex(anos_cob)
        fig.add_scatter(x=anos_cob, y=cob_uf, mode="lines", line=dict(color=RAMPA_AZUL[1], width=2), name="UF",
                        legendgroup="uf", showlegend=j == 1, hovertemplate="UF, %{x}: %{y:.1f}%<extra></extra>",
                        row=2, col=j)
        fig.add_scatter(x=anos_cob, y=cob_mun, mode="lines+markers", line=dict(color=AZUL, width=2),
                        marker=dict(size=5), name="municípios com casos", legendgroup="mun", showlegend=j == 1,
                        hovertemplate=f"{len(mun)} município(s) com casos, %{{x}}: %{{y:.1f}}%<extra></extra>",
                        row=2, col=j)
        fig.add_hline(y=META, line=dict(color=TEXTO_2, width=1, dash="dash"), row=2, col=j)
        fig.update_yaxes(range=[40, 125], ticksuffix="%", row=2, col=j)
        fig.update_xaxes(dtick=1, tickfont=dict(size=12), row=2, col=j)
    layout(fig, altura=540, legend=dict(orientation="h", x=1, xanchor="right", y=-0.08),
           margin=dict(l=10, r=10, t=40, b=40))
    for a in fig.layout.annotations[:2 * len(focos)]:
        a.update(font=dict(size=14, color=TEXTO_2))
    return fig
