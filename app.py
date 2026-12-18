import pandas as pd
import matplotlib.pyplot as plt
import streamlit as st

from dimensionamento import RECHEIOS_FSP, RECHEIOS_SSP
from simulador import simular_torre

import json
from gerador_3d import (
    montar_parametros_3d,
    criar_figura_plotly_3d,
    gerar_stl_bytes,
    gerar_macro_freecad,
)


st.set_page_config(
    page_title="Torre de Resfriamento (MDCT)",
    layout="wide",
)

st.title("Dimensionamento de Torre de Resfriamento Contracorrente (MDCT)")
st.caption("Metodologia de Mohiuddin & Kant (1996) — Integração de Merkel por Tchebyshev")


# ============================================================
# BARRA LATERAL: ENTRADAS DE PROJETO
# ============================================================

with st.sidebar:
    st.header("Parâmetros de Projeto")

    st.subheader("1. Ar de Entrada")
    bulbo_seco = st.number_input("Bulbo seco (°C)", value=29.3, step=0.1, format="%.2f")
    bulbo_umido = st.number_input("Bulbo úmido (°C)", value=26.0, step=0.1, format="%.2f")
    pressao_atm = st.number_input(
        "Pressão atmosférica (bar)", value=1.01325, step=0.001, format="%.5f"
    )

    st.subheader("2. Água de Processo")
    t_agua_entrada = st.number_input(
        "Temperatura de entrada (°C)", value=35.0, step=0.5, format="%.2f"
    )
    estimar_two = st.checkbox("Estimar saída pela Eq. (12) do artigo", value=True)
    two_eq12 = (t_agua_entrada + 2.0 * bulbo_umido + bulbo_seco) / 4.0

    if estimar_two:
        t_agua_saida = two_eq12
        st.info(f"Saída estimada (Eq. 12): **{t_agua_saida:.3f} °C**")
    else:
        t_agua_saida = st.number_input(
            "Temperatura de saída (°C)", value=29.075, step=0.25, format="%.3f"
        )

    vazao_agua_m3h = st.number_input(
        "Vazão de água (m³/h)", value=2.0, min_value=0.01, step=0.1, format="%.3f"
    )

    with st.expander("Propriedades da água"):
        densidade_agua = st.number_input(
            "Densidade (kg/m³)", value=994.0, step=1.0, format="%.1f"
        )
        cp_agua = st.number_input(
            "Calor específico (kJ/kg·K)", value=4.186, step=0.001, format="%.3f"
        )

    st.subheader("3. Cargas (L, G) e Seção")
    modo_label = st.selectbox(
        "Critério de definição",
        [
            "Automático (L=12000 / G máx=7800)",
            "Carga hidráulica L manual",
            "Carga de ar G manual",
            "Lado quadrado fixo (m)",
            "Diâmetro circular fixo (m)",
        ],
    )

    mapa_modo = {
        "Automático (L=12000 / G máx=7800)": "automatico",
        "Carga hidráulica L manual": "L_manual",
        "Carga de ar G manual": "G_manual",
        "Lado quadrado fixo (m)": "lado_fixo",
        "Diâmetro circular fixo (m)": "diametro_fixo",
    }
    modo_cargas = mapa_modo[modo_label]
    valor_carga_ou_dim = None

    if modo_cargas == "L_manual":
        valor_carga_ou_dim = st.number_input(
            "Carga hidráulica L (kg/h·m²)", value=9500.0, step=250.0, format="%.1f"
        )
    elif modo_cargas == "G_manual":
        valor_carga_ou_dim = st.number_input(
            "Carga de ar G (kg/h·m²)", value=7800.0, step=200.0, format="%.1f"
        )
    elif modo_cargas == "lado_fixo":
        valor_carga_ou_dim = st.number_input(
            "Lado interno quadrado (m)", value=0.50, min_value=0.05, step=0.05, format="%.3f"
        )
    elif modo_cargas == "diametro_fixo":
        valor_carga_ou_dim = st.number_input(
            "Diâmetro interno circular (m)", value=0.55, min_value=0.05, step=0.05, format="%.3f"
        )

    st.subheader("4. Recheio")
    conjunto_recheio = st.selectbox("Tipo de recheio", ["SSP", "FSP", "Personalizado"])

    codigo_recheio = "PN-11"
    delta_pv_ssp = None
    metodo_delta_pv = "mais_proximo"
    lambda_custom = 1.0
    m_custom = 0.60

    if conjunto_recheio == "SSP":
        codigos_ssp = list(RECHEIOS_SSP.keys())
        codigo_recheio = st.selectbox(
            "Código (Tabela 3)", codigos_ssp, index=codigos_ssp.index("PN-11")
        )
        modo_dpv = st.selectbox(
            "Seleção de Δpv (Tabela 3)",
            [
                "Automático (ponto mais próximo — artigo)",
                "Automático (interpolação bilinear)",
                "Manual",
            ],
        )
        if modo_dpv == "Automático (ponto mais próximo — artigo)":
            metodo_delta_pv = "mais_proximo"
            delta_pv_ssp = None
        elif modo_dpv == "Automático (interpolação bilinear)":
            metodo_delta_pv = "interpolacao"
            delta_pv_ssp = None
        else:
            dpv_in = st.number_input(
                "Δpv manual (0 = não calcular ΔP)",
                value=34.45 if codigo_recheio == "PN-11" else 0.0,
                min_value=0.0,
                step=0.5,
                format="%.2f",
            )
            delta_pv_ssp = dpv_in if dpv_in > 0 else None
    elif conjunto_recheio == "FSP":
        codigo_recheio = st.selectbox("Deck (Tabelas 1 e 2)", list(RECHEIOS_FSP.keys()))
    else:
        lambda_custom = st.number_input("Parâmetro λ", value=1.00, min_value=0.01, step=0.05)
        m_custom = st.number_input("Expoente m", value=0.60, min_value=0.0, step=0.05)
        dpv_in = st.number_input(
            "Δpv (pressões dinâmicas/m; 0 = omitir)", value=0.0, min_value=0.0, step=0.5
        )
        delta_pv_ssp = dpv_in if dpv_in > 0 else None

    st.subheader("5. Ventilador e Água")
    tipo_tiragem = st.selectbox("Tiragem", ["FD", "ID"], index=0)
    eficiencia_vent = st.slider("Eficiência estimada do ventilador (%)", 30, 85, 60) / 100.0
    ciclos_conc = st.number_input("Ciclos de concentração (πc)", value=5.0, min_value=1.5, step=0.5)
    arraste_pct = st.number_input("Perda por arraste W (%)", value=0.20, min_value=0.0, step=0.05)


# ============================================================
# EXECUÇÃO DA SIMULAÇÃO
# ============================================================

try:
    res = simular_torre(
        bulbo_seco=bulbo_seco,
        bulbo_umido=bulbo_umido,
        pressao_atmosferica=pressao_atm,
        temperatura_agua_entrada=t_agua_entrada,
        temperatura_agua_saida=t_agua_saida,
        estimar_two_artigo=False,
        vazao_agua_m3h=vazao_agua_m3h,
        densidade_agua=densidade_agua,
        cp_agua=cp_agua,
        modo_cargas=modo_cargas,
        valor_carga_ou_dim=valor_carga_ou_dim,
        conjunto_recheio=conjunto_recheio,
        codigo_recheio=codigo_recheio,
        delta_pv_ssp=delta_pv_ssp,
        metodo_delta_pv=metodo_delta_pv,
        lambda_custom=lambda_custom,
        m_custom=m_custom,
        tipo_tiragem=tipo_tiragem,
        eficiencia_ventilador=eficiencia_vent,
        ciclos_concentracao=ciclos_conc,
        perda_arraste_pct=arraste_pct,
    )
except ValueError as erro:
    st.error(f"Verifique os dados de entrada: {erro}")
    st.stop()


# ============================================================
# INDICADORES PRINCIPAIS E ALERTAS
# ============================================================

term = res["termico"]
geom = res["geom_base"]
rec = res["recheio"]
vent = res["ventilador"]
agua = res["agua"]
psi = res["psicrometria"]
c = res["geom_comp"]["cilindrica"]
q = res["geom_comp"]["quadrada"]

col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("Carga Térmica", f"{term['carga_termica_kw']:.2f} kW")
col2.metric("Razão L/G", f"{term['razao_L_G']:.4f}")
col3.metric("KaV/L (NTU)", f"{term['ntu']:.4f}")
col4.metric("Área de Piso", f"{geom['area_eq12']:.4f} m²")
col5.metric("Altura Recheio (PH)", f"{rec['altura_ph']:.3f} m")
col6.metric(f"Ventilador ({vent['tipo_tiragem']})", f"{vent['Q_m3_min']:.2f} m³/min")

for alerta in res["alertas"]:
    st.warning(alerta)


# ============================================================
# ABAS DE RESULTADOS
# ============================================================

aba1, aba2, aba3, aba4 = st.tabs([
    "Resumo & Geometria",
    "Psicrometria & Merkel",
    "Comparativo SSP (Tabela 3)",
    "Modelo 3D (CAD)",
])


with aba1:
    c_esq, c_dir = st.columns(2)

    with c_esq:
        st.subheader("Cargas, Recheio e Ventilador")
        dp_txt = f"{rec['delta_p_pa']:.2f} Pa" if rec["delta_p_pa"] is not None else "Não calculada"
        c4_txt = f"{rec['C4']:.2f}" if rec["C4"] is not None else "Não calculado"
        pot_rec_txt = (
            f"{vent['potencia_kw_recheio']:.3f} kW"
            if vent["potencia_kw_recheio"] is not None
            else "Não calculada"
        )
        df_resumo = pd.DataFrame([
            ("Range / Approach", f"{term['range_c']:.2f} °C / {term['approach_c']:.2f} °C"),
            ("Carga de água (L)", f"{res['cargas']['L']:.2f} kg/(h·m²)"),
            ("Carga de ar (G)", f"{res['cargas']['G']:.2f} kg/(h·m²)"),
            ("Velocidade do ar (v1)", f"{geom['velocidade_ar_entrada']:.3f} m/s"),
            ("Volume de recheio", f"{res['geom_comp']['volume_recheio']:.4f} m³"),
            ("Perda de carga (C4 / ΔP)", f"{c4_txt} / {dp_txt}"),
            ("Potência ventilador (artigo)", f"{vent['potencia_kw']:.3f} kW ({vent['potencia_hp']:.3f} hp)"),
            (f"Checagem só recheio (η={eficiencia_vent:.0%})", pot_rec_txt),
        ], columns=["Parâmetro", "Valor"])
        st.dataframe(df_resumo, hide_index=True)
        dpv_txt = (
            f"{rec['delta_pv']:.2f} ({rec['origem_delta_pv']})"
            if rec.get("delta_pv") is not None
            else rec.get("origem_delta_pv", "—")
        )


        st.subheader("Balanço Hídrico")
        df_agua = pd.DataFrame([
            ("Evaporação (E — Eq. 18)", f"{agua['E_pct']:.3f} %", f"{agua['E_kgh']:.2f} kg/h"),
            ("Evaporação (regra 1% / 5,56 °C)", f"{agua['E_regra_pct']:.3f} %", "—"),
            ("Arraste / vento (W)", f"{agua['W_pct']:.3f} %", f"{agua['W_kgh']:.2f} kg/h"),
            ("Purga / Blowdown (B — Eq. 20)", f"{agua['B_pct']:.3f} %", f"{agua['B_kgh']:.2f} kg/h"),
            ("Reposição / Make-up (M — Eq. 19)", f"{agua['M_pct']:.3f} %", f"{agua['M_kgh']:.2f} kg/h"),
        ], columns=["Parcela", "% Circulante", "Vazão"])
        st.dataframe(df_agua, hide_index=True)

    with c_dir:
        st.subheader("Geometria Construtiva (Eq. 14 — Mesma Área e PH)")
        df_geom = pd.DataFrame([
            ("Dimensão D_vento (m)", f"{c['dimensao_vento']:.3f}", f"{q['dimensao_vento']:.3f}"),
            ("Perímetro (m)", f"{c['perimetro']:.3f}", f"{q['perimetro']:.3f}"),
            ("Altura total Eq. 14 (m)", f"{c['altura_total']:.3f}", f"{q['altura_total']:.3f}"),
            ("Área lateral recheio (m²)", f"{c['area_lat_recheio']:.3f}", f"{q['area_lat_recheio']:.3f}"),
            ("Área lateral total (m²)", f"{c['area_lat_total']:.3f}", f"{q['area_lat_total']:.3f}"),
            ("Volume interno total (m³)", f"{c['volume_total']:.4f}", f"{q['volume_total']:.4f}"),
            ("Esbeltez (H / D_vento)", f"{c['esbeltez']:.2f}", f"{q['esbeltez']:.2f}"),
        ], columns=["Parâmetro", "Cilíndrica", "Quadrada"])
        st.dataframe(df_geom, hide_index=True)
        st.caption(
            f"Vento na diagonal da torre quadrada (d = {q['diagonal']:.3f} m): "
            f"H = {q['altura_total_diagonal']:.3f} m. "
            "Internos indicados para MDCT contracorrente: Downspray + eliminador celular."
        )

        # Botão para exportar resumo em CSV (compatível com Excel PT-BR via ';')
        csv_bytes = df_resumo.to_csv(index=False, sep=";").encode("utf-8-sig")
        st.download_button(
            label="Baixar resumo (.csv)",
            data=csv_bytes,
            file_name="dimensionamento_torre.csv",
            mime="text/csv",
        )

with aba2:
    c_psi, c_graf = st.columns([1, 1.4])

    with c_psi:
        st.subheader("Propriedades Psicrométricas")
        df_psi = pd.DataFrame([
            ("Umidade entrada (w1)", f"{psi['w1']:.6f} kg/kg_da"),
            ("Umidade relativa entrada", f"{psi['ur1']:.2f} %"),
            ("Entalpia entrada (i1)", f"{psi['i1']:.2f} kJ/kg_da"),
            ("Densidade entrada (ρ1)", f"{psi['rho1']:.4f} kg_da/m³"),
            ("Temp. ar saída (t2*)", f"{psi['t_ar_saida']:.2f} °C"),
            ("Umidade saída (w2)", f"{psi['w2']:.6f} kg/kg_da"),
            ("Entalpia saída (i2)", f"{psi['i2']:.2f} kJ/kg_da"),
            ("Densidade saída (ρ2)", f"{psi['rho2']:.4f} kg_da/m³"),
        ], columns=["Propriedade", "Valor"])
        st.dataframe(df_psi, hide_index=True)

        st.subheader("Força Motriz ao Longo da Torre")
        df_perfil = pd.DataFrame(res["perfil"])
        st.dataframe(
            df_perfil.style.format({
                "Posição": "{:.2f}",
                "T água (°C)": "{:.2f}",
                "i_a (kJ/kg)": "{:.2f}",
                "i_s (kJ/kg)": "{:.2f}",
                "Δi (kJ/kg)": "{:.2f}",
            }),
            hide_index=True,
        )

    with c_graf:
        st.subheader("Linha de Operação vs. Curva de Saturação")
        fig, ax = plt.subplots(figsize=(7, 5))
        ax.plot(
            df_perfil["T água (°C)"],
            df_perfil["i_a (kJ/kg)"],
            marker="o",
            label="Linha de operação do ar (i_a)",
        )
        ax.plot(
            df_perfil["T água (°C)"],
            df_perfil["i_s (kJ/kg)"],
            marker="s",
            label="Curva de saturação (i'_s)",
        )
        ax.set_xlabel("Temperatura da água (°C)")
        ax.set_ylabel("Entalpia (kJ/kg de ar seco)")
        ax.set_title("Diagrama de Merkel — Torre Contracorrente")
        ax.grid(True, alpha=0.4)
        ax.legend()
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

with aba3:
    st.subheader("Comparação dos Recheios SSP (Tabela 3) para esta Condição")
    df_ssp = pd.DataFrame(res["comparativo_ssp"]).sort_values("PH (m)")
    st.dataframe(
        df_ssp.style.format(
            {
                "λ": "{:.3f}",
                "m": "{:.2f}",
                "Ka/L (m⁻¹)": "{:.4f}",
                "PH (m)": "{:.3f}",
                "Δpv": "{:.2f}",
                "C4": "{:.2f}",
                "ΔP (Pa)": "{:.2f}",
                "Vol. recheio (m³)": "{:.4f}",
                "H quadrada (m)": "{:.3f}",
                "H cilíndrica (m)": "{:.3f}",
            },
            na_rep="—",
        ),
        hide_index=True,
    )


with aba4:
    st.subheader("Prévia 3D Preliminar e Exportação CAD")

    col_cfg, col_view = st.columns([1, 2.2])

    with col_cfg:
        st.markdown("**Ajustes construtivos do 3D**")
        geo_3d = st.radio(
            "Seção transversal",
            ["Quadrada", "Cilíndrica"],
            horizontal=True,
        )
        geo_key = "quadrada" if geo_3d == "Quadrada" else "cilindrica"

        esp_mm = st.number_input("Espessura da parede (mm)", value=6.0, min_value=2.0, max_value=30.0, step=1.0)
        h_bacia = st.number_input("Altura da bacia fria (m)", value=0.25, min_value=0.10, max_value=1.00, step=0.05)
        h_plenum_inf = st.number_input("Altura do plenum inferior (m)", value=0.35, min_value=0.15, max_value=1.20, step=0.05)
        h_aspersao = st.number_input("Zona de aspersão / downspray (m)", value=0.18, min_value=0.10, max_value=0.60, step=0.02)
        h_elim = st.number_input("Altura do eliminador de gotas (m)", value=0.12, min_value=0.06, max_value=0.30, step=0.02)
        opacidade = st.slider("Transparência da carcaça (prévia)", 0.10, 0.90, 0.25, step=0.05)

        params_3d = montar_parametros_3d(
            res,
            geometria=geo_key,
            espessura_parede_mm=esp_mm,
            altura_bacia_m=h_bacia,
            altura_plenum_inf_m=h_plenum_inf,
            altura_aspersao_m=h_aspersao,
            altura_eliminador_m=h_elim,
        )

        st.markdown("**Cotas do modelo 3D**")
        st.write(f"- Seção interna: `{params_3d['dim_interna']*1000:.0f} mm` (externa: `{params_3d['dim_externa']*1000:.0f} mm`)")
        st.write(f"- Recheio ({params_3d['codigo_recheio']}): `{params_3d['altura_recheio']:.3f} m`")
        st.write(f"- Altura Eq. (14): `{params_3d['h_eq14']:.3f} m`")
        st.write(f"- Altura construtiva do 3D: `{params_3d['h_carcaca']:.3f} m`")
        st.write(f"- Bocal do ventilador ({params_3d['tipo_tiragem']}): `Ø {params_3d['diam_vent']*1000:.0f} mm`")

        if params_3d["h_carcaca"] > params_3d["h_eq14"] + 1e-3:
            st.info(
                "A soma das zonas internas (bacia + plenums + recheio + aspersão + eliminador) "
                "superou a estimativa da Eq. (14), algo comum em torres compactas; o 3D adotou a altura construtiva."
            )

        assinatura_3d = json.dumps(params_3d, sort_keys=True)

        if st.button("Gerar arquivos 3D (.FCMacro e .STL)", type="primary"):
            st.session_state["modelo_3d"] = {
                "assinatura": assinatura_3d,
                "stl": gerar_stl_bytes(params_3d),
                "macro": gerar_macro_freecad(params_3d).encode("utf-8"),
                "nome_base": f"torre_{geo_key}_{params_3d['tipo_tiragem'].lower()}_{params_3d['codigo_recheio'].replace(' ', '_')}",
            }

        modelo_salvo = st.session_state.get("modelo_3d")
        if modelo_salvo is not None:
            if modelo_salvo["assinatura"] != assinatura_3d:
                st.warning("Parâmetros alterados após a geração. Clique em 'Gerar arquivos 3D' para atualizar.")
            else:
                st.success("Arquivos 3D prontos para download:")
                st.download_button(
                    label="Baixar Macro FreeCAD (.FCMacro)",
                    data=modelo_salvo["macro"],
                    file_name=f"{modelo_salvo['nome_base']}.FCMacro",
                    mime="text/x-python",
                )
                st.download_button(
                    label="Baixar Malha 3D (.STL)",
                    data=modelo_salvo["stl"],
                    file_name=f"{modelo_salvo['nome_base']}.stl",
                    mime="application/octet-stream",
                )

    with col_view:
        fig_3d = criar_figura_plotly_3d(params_3d, opacidade_carcaca=opacidade)
        st.plotly_chart(fig_3d, use_container_width=True)

