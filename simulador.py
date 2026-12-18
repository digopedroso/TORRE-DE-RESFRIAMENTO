import math

from psicrometria import (
    razao_umidade_ar,
    razao_umidade_saturada,
    pressao_saturacao_agua,
    pressao_parcial_vapor,
    umidade_relativa,
    entalpia_ar_umido,
    entalpia_ar_saturado,
    massa_especifica_ar_umido,
)
from dimensionamento import (
    RECHEIOS_FSP,
    RECHEIOS_SSP,
    definir_cargas_mdct,
    geometria_base_mdct,
    obter_delta_pv_ssp,
    dimensionar_recheio_ssp,
    dimensionar_recheio_fsp,
    dimensionar_ventilador,
    balanco_hidrico,
    comparar_geometrias_mdct,
)



def simular_torre(
    bulbo_seco=29.3,
    bulbo_umido=26.0,
    pressao_atmosferica=1.01325,
    temperatura_agua_entrada=35.0,
    temperatura_agua_saida=29.075,
    estimar_two_artigo=False,
    vazao_agua_m3h=2.0,
    densidade_agua=994.0,
    cp_agua=4.186,
    modo_cargas="automatico",
    valor_carga_ou_dim=None,
    conjunto_recheio="SSP",
    codigo_recheio="PN-11",
    delta_pv_ssp=None,
    metodo_delta_pv="mais_proximo",
    lambda_custom=1.0,
    m_custom=0.60,
    tipo_tiragem="FD",
    eficiencia_ventilador=0.60,
    ciclos_concentracao=5.0,
    perda_arraste_pct=0.2,
):
    """
    Executa o dimensionamento completo (Parte I + Parte II de Mohiuddin & Kant)
    para torre de resfriamento contracorrente de tiragem mecânica (MDCT).
    """
    if bulbo_umido > bulbo_seco:
        raise ValueError("A temperatura de bulbo úmido não pode ser maior que a de bulbo seco.")

    two_estimada = (temperatura_agua_entrada + 2.0 * bulbo_umido + bulbo_seco) / 4.0
    if estimar_two_artigo:
        temperatura_agua_saida = two_estimada

    if temperatura_agua_saida >= temperatura_agua_entrada:
        raise ValueError("A temperatura de saída da água deve ser menor que a de entrada.")
    if temperatura_agua_saida <= bulbo_umido:
        raise ValueError("A temperatura de saída da água deve ser maior que o bulbo úmido do ar.")
    if vazao_agua_m3h <= 0:
        raise ValueError("A vazão volumétrica de água deve ser maior que zero.")

    # 1. Psicrometria (entrada e saída do ar)
    w1 = razao_umidade_ar(bulbo_seco, bulbo_umido, pressao_atmosferica)
    pws_bu = pressao_saturacao_agua(bulbo_umido)
    ws_bu = razao_umidade_saturada(bulbo_umido, pressao_atmosferica)
    pv1 = pressao_parcial_vapor(w1, pressao_atmosferica)
    ur1 = umidade_relativa(bulbo_seco, w1, pressao_atmosferica)
    i1 = entalpia_ar_umido(bulbo_seco, w1)
    rho1 = massa_especifica_ar_umido(bulbo_seco, w1, pressao_atmosferica)

    t_ar_saida = (temperatura_agua_entrada + temperatura_agua_saida) / 2.0
    w2 = razao_umidade_saturada(t_ar_saida, pressao_atmosferica)
    i2 = entalpia_ar_saturado(t_ar_saida, pressao_atmosferica)
    rho2 = massa_especifica_ar_umido(t_ar_saida, w2, pressao_atmosferica)

    # 2. Balanço energético e L/G
    range_c = temperatura_agua_entrada - temperatura_agua_saida
    approach_c = temperatura_agua_saida - bulbo_umido
    razao_L_G = (i2 - i1) / (cp_agua * range_c)

    if razao_L_G <= 0:
        raise ValueError(
            "Razão L/G <= 0: a entalpia de saída estimada ficou menor ou igual à de entrada."
        )

    # 3. Análise ao longo da torre (pontos operacionais + Tchebyshev)
    pontos_operacao = [
        (0.0, "Saída água (base)"),
        (0.1, "Tchebyshev (0.1)"),
        (0.4, "Tchebyshev (0.4)"),
        (0.5, "Meio da torre"),
        (0.6, "Tchebyshev (0.6)"),
        (0.9, "Tchebyshev (0.9)"),
        (1.0, "Entrada água (topo)"),
    ]
    perfil = []
    deltas_tcheb = []

    for pos, ref in pontos_operacao:
        t_w = temperatura_agua_saida + pos * range_c
        i_a = i1 + razao_L_G * cp_agua * (t_w - temperatura_agua_saida)
        i_s = entalpia_ar_saturado(t_w, pressao_atmosferica)
        delta_i = i_s - i_a
        perfil.append({
            "Posição": pos,
            "Referência": ref,
            "T água (°C)": t_w,
            "i_a (kJ/kg)": i_a,
            "i_s (kJ/kg)": i_s,
            "Δi (kJ/kg)": delta_i,
        })
        if pos in (0.1, 0.4, 0.6, 0.9):
            deltas_tcheb.append(delta_i)

    delta_min = min(p["Δi (kJ/kg)"] for p in perfil)
    if any(d <= 0 for d in deltas_tcheb) or delta_min <= 0:
        raise ValueError(
            f"Cruzamento térmico detectado (Δi mínimo = {delta_min:.2f} kJ/kg). "
            "Aumente o approach ou reveja as temperaturas."
        )

    # 4. Integral de Merkel (Tchebyshev 4 pontos)
    ntu = cp_agua * (range_c / 4.0) * sum(1.0 / d for d in deltas_tcheb)

    # 5. Vazões mássicas e carga térmica
    vazao_agua_s = (vazao_agua_m3h / 3600.0) * densidade_agua
    vazao_agua_hora = vazao_agua_m3h * densidade_agua
    vazao_ar_s = vazao_agua_s / razao_L_G
    carga_termica_kw = vazao_agua_s * cp_agua * range_c

    # 6. Definição de cargas L e G
    L_manual = None
    if modo_cargas == "L_manual":
        if not valor_carga_ou_dim or valor_carga_ou_dim <= 0:
            raise ValueError("Informe uma carga hidráulica L > 0.")
        L_manual = valor_carga_ou_dim
    elif modo_cargas == "G_manual":
        if not valor_carga_ou_dim or valor_carga_ou_dim <= 0:
            raise ValueError("Informe uma carga de ar G > 0.")
        L_manual = valor_carga_ou_dim * razao_L_G
    elif modo_cargas == "lado_fixo":
        if not valor_carga_ou_dim or valor_carga_ou_dim <= 0:
            raise ValueError("Informe um lado quadrado > 0.")
        area_fixa = valor_carga_ou_dim ** 2
        L_manual = vazao_agua_hora / area_fixa
    elif modo_cargas == "diametro_fixo":
        if not valor_carga_ou_dim or valor_carga_ou_dim <= 0:
            raise ValueError("Informe um diâmetro > 0.")
        area_fixa = math.pi * (valor_carga_ou_dim ** 2) / 4.0
        L_manual = vazao_agua_hora / area_fixa

    carga_L, carga_G, alertas = definir_cargas_mdct(razao_L_G, L_manual=L_manual)

    geom = geometria_base_mdct(
        vazao_agua_hora,
        carga_termica_kw,
        carga_L,
        cp_agua,
        temperatura_agua_entrada,
        temperatura_agua_saida,
        vazao_ar_s,
        rho1,
    )

    # 7. Recheio e perda de carga
    # 7. Recheio e perda de carga
    conjunto = conjunto_recheio.upper()
    if conjunto == "SSP":
        dpv = delta_pv_ssp if (delta_pv_ssp is not None and delta_pv_ssp > 0) else None
        rec = dimensionar_recheio_ssp(
            codigo_recheio,
            ntu,
            razao_L_G,
            delta_pv=dpv,
            v1=geom["velocidade_ar_entrada"],
            rho_entrada=rho1,
            L=carga_L,
            metodo_delta_pv=metodo_delta_pv,
        )
    elif conjunto == "FSP":
        rec = dimensionar_recheio_fsp(
            codigo_recheio,
            ntu,
            razao_L_G,
            temperatura_agua_entrada,
            carga_L,
            carga_G,
            rho1,
            geom["velocidade_ar_entrada"],
        )
    elif conjunto == "PERSONALIZADO":
        if lambda_custom <= 0:
            raise ValueError("O parâmetro λ do recheio personalizado deve ser > 0.")
        ka_L = lambda_custom * (razao_L_G ** (-m_custom))
        altura_ph = ntu / ka_L
        dpv = delta_pv_ssp if (delta_pv_ssp is not None and delta_pv_ssp > 0) else None
        C4 = dpv * altura_ph if dpv is not None else None
        dp_pa = (
            C4 * 0.5 * rho1 * (geom["velocidade_ar_entrada"] ** 2)
            if C4 is not None
            else None
        )
        rec = {
            "codigo": "Personalizado",
            "tipo": "Catálogo",
            "lambda": lambda_custom,
            "m": m_custom,
            "ka_L": ka_L,
            "altura_ph": altura_ph,
            "delta_pv": dpv,
            "origem_delta_pv": "Valor manual informado" if dpv is not None else "Não informado",
            "C4": C4,
            "delta_p_pa": dp_pa,
        }
    else:
        raise ValueError("conjunto_recheio deve ser 'SSP', 'FSP' ou 'PERSONALIZADO'.")

    # 8. Comparação geométrica (cilíndrica vs. quadrada)
    geom_comp = comparar_geometrias_mdct(geom["area_eq12"], rec["altura_ph"])

    # 9. Ventilador
    vent = dimensionar_ventilador(
        vazao_agua_hora,
        razao_L_G,
        rho1,
        rho2,
        tipo_tiragem=tipo_tiragem,
        delta_p_recheio_pa=rec["delta_p_pa"],
        eficiencia_ventilador=eficiencia_ventilador,
    )

    if (
        vent["potencia_kw_recheio"] is not None
        and vent["potencia_kw_recheio"] >= 0.85 * vent["potencia_kw"]
    ):
        alertas.append(
            "A potência apenas para vencer o recheio já consome >= 85% da estimativa "
            "da regra do artigo; preveja folga no motor ou avalie recheio com menor ΔP."
        )

    # 10. Balanço hídrico
    agua = balanco_hidrico(
        w1,
        w2,
        razao_L_G,
        vazao_agua_hora,
        temperatura_agua_entrada,
        temperatura_agua_saida,
        ciclos_concentracao=ciclos_concentracao,
        perda_arraste_pct=perda_arraste_pct,
    )
    if agua["alerta"]:
        alertas.append(agua["alerta"])

    # 11. Comparativo de todos os recheios SSP (Tabela 3)
    comparativo_ssp = []
    v1_comp = geom["velocidade_ar_entrada"]
    q_din = 0.5 * rho1 * (v1_comp ** 2)

    for cod, dados in RECHEIOS_SSP.items():
        ka_l_i = dados["lambda"] * (razao_L_G ** (-dados["m"]))
        ph_i = ntu / ka_l_i
        dpv_i, _ = obter_delta_pv_ssp(cod, carga_L, v1_comp, metodo=metodo_delta_pv)
        c4_i = dpv_i * ph_i if dpv_i is not None else None
        dp_pa_i = c4_i * q_din if c4_i is not None else None

        comparativo_ssp.append({
            "Código": cod,
            "Tipo": dados["tipo"],
            "λ": dados["lambda"],
            "m": dados["m"],
            "Ka/L (m⁻¹)": ka_l_i,
            "PH (m)": ph_i,
            "Δpv": dpv_i,
            "C4": c4_i,
            "ΔP (Pa)": dp_pa_i,
            "Vol. recheio (m³)": geom["area_eq12"] * ph_i,
            "H quadrada (m)": ph_i + 1.5 * geom["lado_quadrado"],
            "H cilíndrica (m)": ph_i + 1.5 * geom["diametro_circular"],
        })


    return {
        "entradas": {
            "bulbo_seco": bulbo_seco,
            "bulbo_umido": bulbo_umido,
            "pressao_atmosferica": pressao_atmosferica,
            "temperatura_agua_entrada": temperatura_agua_entrada,
            "temperatura_agua_saida": temperatura_agua_saida,
            "two_estimada": two_estimada,
            "vazao_agua_m3h": vazao_agua_m3h,
            "densidade_agua": densidade_agua,
            "cp_agua": cp_agua,
        },
        "psicrometria": {
            "pws_bu": pws_bu,
            "ws_bu": ws_bu,
            "w1": w1,
            "pv1": pv1,
            "ur1": ur1,
            "i1": i1,
            "rho1": rho1,
            "t_ar_saida": t_ar_saida,
            "w2": w2,
            "i2": i2,
            "rho2": rho2,
        },
        "termico": {
            "range_c": range_c,
            "approach_c": approach_c,
            "razao_L_G": razao_L_G,
            "ntu": ntu,
            "vazao_agua_s": vazao_agua_s,
            "vazao_agua_hora": vazao_agua_hora,
            "vazao_ar_s": vazao_ar_s,
            "carga_termica_kw": carga_termica_kw,
            "delta_min": delta_min,
        },
        "perfil": perfil,
        "cargas": {"L": carga_L, "G": carga_G},
        "geom_base": geom,
        "recheio": rec,
        "geom_comp": geom_comp,
        "ventilador": vent,
        "agua": agua,
        "alertas": alertas,
        "comparativo_ssp": comparativo_ssp,
    }
