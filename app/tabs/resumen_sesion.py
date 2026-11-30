"""Pestaña de resumen de sesión y ritmo de vueltas (SIE-F1)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import (
    _laptime_segundos,
    grafico_boxplot_ritmo,
    grafico_cuadrante_consistencia,
    grafico_ritmo_vueltas,
)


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

    # Crónica automática de Pit Wall (100% estadística)
    if col_p in laps_df.columns:
        df_cron = laps_df.copy()
        df_cron["_s"] = _laptime_segundos(df_cron)
        df_cron = df_cron[df_cron["_s"].notna() & (df_cron["_s"] > 0)]
        if excluir and "es_anomalia" in df_cron.columns:
            df_cron = df_cron[~df_cron["es_anomalia"].fillna(False)]
        if not df_cron.empty:
            vr = df_cron.loc[df_cron["_s"].idxmin()]
            meds = df_cron.groupby(col_p)["_s"].median().sort_values()
            iqrs = df_cron.groupby(col_p)["_s"].agg(lambda s: float(s.quantile(0.75) - s.quantile(0.25)) if len(s) >= 3 else 999.0).sort_values()
            mejor_med_p, mejor_med_s = str(meds.index[0]), float(meds.iloc[0])
            cons_p, cons_iqr = str(iqrs.index[0]), float(iqrs.iloc[0])
            col_v = "numero_vuelta" if "numero_vuelta" in df_cron.columns else "LapNumber"
            vr_v = int(vr[col_v]) if col_v in vr and pd.notna(vr[col_v]) else "?"
            st.markdown(
                f'<div style="background:#FFFFFF; border:1px solid rgba(28,28,28,0.14); border-left:4px solid #277B47; '
                f'border-radius:8px; padding:12px 16px; margin:8px 0 14px 0; font-family:\'IBM Plex Mono\',monospace; font-size:0.78rem; color:#1C1C1C;">'
                f'<strong>RESUMEN DE PIT WALL:</strong> '
                f'Mejor ritmo mediano: <strong>{mejor_med_p}</strong> ({mejor_med_s:.3f}s) · '
                f'Más consistente (IQR): <strong>{cons_p}</strong> ({cons_iqr:.3f}s) · '
                f'Vuelta rápida: <strong>{vr[col_p]}</strong> V{vr_v} ({float(vr["_s"]):.3f}s)'
                f'</div>',
                unsafe_allow_html=True,
            )

    fig_quad = grafico_cuadrante_consistencia(df_graf, excluir_anomalias=excluir)
    st.plotly_chart(fig_quad, width="stretch", config={"displayModeBar": False, "responsive": True})
