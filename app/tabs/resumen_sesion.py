"""Pestaña de resumen de sesión y ritmo de vueltas (SIE-F1)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import _laptime_segundos, grafico_boxplot_ritmo, grafico_ritmo_vueltas


def render_resumen_sesion(laps_df: pd.DataFrame) -> None:
    """Renderiza KPIs, selector de filtro de ritmo y tabla de vueltas."""
    if laps_df is None or laps_df.empty:
        st.info("Selecciona o carga una sesión con vueltas para visualizar el resumen.")
        return

    col_piloto = "id_piloto" if "id_piloto" in laps_df.columns else "Driver"
    total_vueltas = len(laps_df)
    total_pilotos = int(laps_df[col_piloto].nunique()) if col_piloto in laps_df.columns else 0
    total_anomalias = int(laps_df["es_anomalia"].sum()) if "es_anomalia" in laps_df.columns else 0

    c1, c2, c3 = st.columns(3)
    c1.metric("Total de vueltas", total_vueltas)
    c2.metric("Pilotos", total_pilotos)
    c3.metric(
        "Vueltas Pit / SC",
        total_anomalias,
        help="Vueltas fuera del ritmo normal (boxes, Safety Car, VSC o banderas amarillas).",
    )

    excluir = st.toggle(
        "Excluir vueltas lentas / Pit / Safety Car en gráfico de ritmo",
        value=True,
        help="Los registros nunca se eliminan; solo se ocultan para analizar ritmo puro.",
    )
    col_p = "id_piloto" if "id_piloto" in laps_df.columns else "Driver"
    pilotos_disp = sorted(laps_df[col_p].dropna().astype(str).unique().tolist()) if col_p in laps_df.columns else []
    default_p = pilotos_disp[:5]
    if col_p in laps_df.columns:
        tmp = pd.DataFrame({col_p: laps_df[col_p].astype(str), "_s": _laptime_segundos(laps_df)})
        tmp = tmp[tmp["_s"].notna() & (tmp["_s"] > 0)]
        if not tmp.empty:
            top5 = tmp.groupby(col_p)["_s"].median().sort_values().head(5).index.tolist()
            if top5:
                default_p = top5
    sel_pilotos = st.multiselect(
        "Pilotos en el gráfico",
        options=pilotos_disp,
        default=default_p,
    )
    df_graf = laps_df[laps_df[col_p].astype(str).isin(sel_pilotos)] if sel_pilotos and col_p in laps_df.columns else laps_df
    fig = grafico_ritmo_vueltas(df_graf, excluir_anomalias=excluir)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})

    fig_box = grafico_boxplot_ritmo(df_graf, excluir_anomalias=excluir)
    st.plotly_chart(fig_box, width="stretch", config={"displayModeBar": False, "responsive": True})
