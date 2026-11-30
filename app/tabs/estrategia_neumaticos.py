"""Pestaña de estrategia de neumáticos y degradación por stint (SIE-F1)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from components.charts import grafico_degradacion_stints, grafico_stints_pirelli
from components.theme import MCLAREN_RED, grafico_barras_editorial
from src.domain.indicators import calcular_degradacion_stints, estimar_ventana_undercut
from src.etl.openf1_service import extraer_pit_stops_openf1


@st.cache_data(ttl=24 * 3600, show_spinner=False, max_entries=40)
def _cargar_pits_sesion(session_key: int) -> pd.DataFrame:
    return extraer_pit_stops_openf1(int(session_key))


def render_estrategia_neumaticos(laps_df: pd.DataFrame, metadata: dict | None = None) -> None:
    """Calcula y muestra estrategia visual Pirelli, degradación, undercut y ranking de pit stops."""
    if laps_df is None or laps_df.empty:
        st.info("No hay vueltas cargadas para analizar estrategia de neumáticos.")
        return

    st.plotly_chart(
        grafico_stints_pirelli(laps_df),
        width="stretch",
        config={"displayModeBar": False, "responsive": True},
    )
    st.divider()

    c1, c2 = st.columns(2)
    excluir = c1.checkbox(
        "Excluir vueltas de Pit, Safety Car y tráfico",
        value=True,
        help="Oculta entradas/salidas de boxes, Safety Car, VSC y banderas amarillas para medir el desgaste real del neumático.",
    )
    pit_loss = c2.slider("Tiempo perdido en Pit Lane (s)", min_value=16.0, max_value=28.0, value=22.0, step=0.5)
    degradacion = calcular_degradacion_stints(laps_df, excluir_anomalias=excluir)

    if not degradacion:
        st.warning("No hay stints con suficientes vueltas válidas para estimar degradación.")
        return

    st.subheader("⏱️ Ventana de Undercut y Degradación por Compuesto")
    ventana = estimar_ventana_undercut(degradacion, tiempo_pit_lane_s=float(pit_loss))
    if ventana:
        df_vent = pd.DataFrame(ventana).rename(
            columns={"Vueltas para compensar Pit (~22s)": f"Vueltas para compensar Pit ({pit_loss:.1f}s)"}
        )
        st.dataframe(df_vent, width="stretch", hide_index=True)
    else:
        st.info(
            f"Con **{pit_loss:.1f} s** de pérdida estimada en Pit Lane no se detecta una ventana positiva de undercut en estos stints."
        )

    fig = grafico_degradacion_stints(degradacion)
    st.plotly_chart(fig, width="stretch", config={"displayModeBar": False, "responsive": True})
    df_deg_vista = pd.DataFrame(degradacion).rename(
        columns={
            "id_piloto": "Piloto",
            "stint": "Stint",
            "compuesto": "Compuesto",
            "vueltas_analizadas": "Vueltas",
            "degradacion_s_por_vuelta": "Degradación (s/vta)",
            "ritmo_medio_s": "Ritmo medio (s)",
        }
    )
    st.dataframe(df_deg_vista, width="stretch", hide_index=True)

    # Ranking de Pit Stops (OpenF1 /v1/pit)
    session_key = (metadata or {}).get("session_key")
    if session_key:
        st.divider()
        st.subheader("🔧 Ranking de Pit Stops de la Sesión")
        try:
            pits_df = _cargar_pits_sesion(int(session_key))
        except Exception:
            pits_df = pd.DataFrame()
        if pits_df.empty:
            st.info("No hay registros de paradas en boxes disponibles para esta sesión.")
        else:
            # Mapear número de piloto -> código y escudería desde laps_df
            mapa_piloto: dict[int, str] = {}
            mapa_equipo: dict[int, str] = {}
            if "DriverNumber" in laps_df.columns:
                col_p = "id_piloto" if "id_piloto" in laps_df.columns else "Driver"
                for _, r in laps_df.dropna(subset=["DriverNumber"]).drop_duplicates("DriverNumber").iterrows():
                    num = int(r["DriverNumber"])
                    if col_p in laps_df.columns:
                        mapa_piloto[num] = str(r[col_p])
                    if "Team" in laps_df.columns and pd.notna(r.get("Team")):
                        mapa_equipo[num] = str(r["Team"])
            pits_df["Piloto"] = pits_df["driver_number"].map(lambda n: mapa_piloto.get(int(n), f"#{int(n)}") if pd.notna(n) else "—")
            pits_df["Escudería"] = pits_df["driver_number"].map(lambda n: mapa_equipo.get(int(n), "—") if pd.notna(n) else "—")
            pits_df["Duración (s)"] = pits_df["pit_duration"].round(2)
            pits_df["Vuelta"] = pits_df["lap_number"].fillna(0).astype(int)

            cp1, cp2 = st.columns([1, 1.15])
            with cp1:
                st.caption("Top 10 paradas más rápidas (tiempo total en pit lane)")
                st.dataframe(
                    pits_df[["Piloto", "Escudería", "Vuelta", "Duración (s)"]].head(10),
                    width="stretch",
                    hide_index=True,
                )
            with cp2:
                por_eq = pits_df[pits_df["Escudería"] != "—"].groupby("Escudería", as_index=False)["Duración (s)"].mean()
                if not por_eq.empty:
                    por_eq["Duración (s)"] = por_eq["Duración (s)"].round(2)
                    por_eq = por_eq.sort_values("Duración (s)", ascending=True)
                    fig_pit = grafico_barras_editorial(
                        por_eq,
                        categoria_col="Escudería",
                        valor_col="Duración (s)",
                        titulo="Promedio de Pit Stop por Escudería (s)",
                        sufijo_texto=" s",
                        color_lider=MCLAREN_RED,
                        formato_valor=".2f",
                    )
                    st.plotly_chart(fig_pit, width="stretch", config={"displayModeBar": False, "responsive": True})
