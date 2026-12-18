import math


# ============================================================
# 1. CARGAS DE ÁGUA E AR (L e G) - Parte II, p. 57
# ============================================================

def definir_cargas_mdct(razao_L_G, L_manual=None):
    """
    Define as cargas mássicas de água (L) e ar (G) em kg/(h.m²).

    Se L_manual for None, aplica a regra do artigo:
      - inicia com L = 12000 kg/(h.m²)
      - se G > 7800 kg/(h.m²), fixa G = 7800 e recalcula L.
    """
    alertas = []

    if L_manual is None:
        L = 12000.0
        G = L / razao_L_G

        if G > 7800.0:
            G = 7800.0
            L = G * razao_L_G
            alertas.append(
                "G ultrapassaria 7800 kg/(h.m²); "
                "fixado em 7800 e L foi recalculado."
            )
    else:
        L = L_manual
        G = L / razao_L_G

        if G > 7800.0:
            alertas.append(
                "Carga de ar G acima do limite recomendado "
                "para MDCT (7800 kg/(h.m²))."
            )

    if L <= 3000.0:
        alertas.append(
            "Carga de água L <= 3000 kg/(h.m²): "
            "risco de canalização (channeling)."
        )
    elif L >= 15000.0:
        alertas.append(
            "Carga de água L >= 15000 kg/(h.m²): "
            "risco de inundação (flooding)."
        )

    if razao_L_G < 0.75 or razao_L_G > 1.50:
        alertas.append(
            "Razão L/G fora da faixa usual de MDCT (0,75 a 1,50)."
        )

    return L, G, alertas


# ============================================================
# 2. GEOMETRIA DA BASE E VELOCIDADE DO AR - Parte II, Eq. 12 e 13
# ============================================================

def geometria_base_mdct(
    vazao_agua_hora,
    carga_termica_kw,
    L,
    cp_agua,
    t_agua_entrada,
    t_agua_saida,
    vazao_massica_ar_s,
    rho_ar_entrada,
):
    """
    Calcula a área da base pelas Equações (12) e (13),
    as dimensões equivalentes e a velocidade do ar na entrada (m/s).
    """
    delta_t = t_agua_entrada - t_agua_saida

    area_eq12 = vazao_agua_hora / L
    area_eq13 = (carga_termica_kw * 3600.0) / (L * cp_agua * delta_t)

    lado_quadrado = math.sqrt(area_eq12)
    diametro_circular = math.sqrt(4.0 * area_eq12 / math.pi)
    velocidade_ar_entrada = (vazao_massica_ar_s / rho_ar_entrada) / area_eq12

    return {
        "area_eq12": area_eq12,
        "area_eq13": area_eq13,
        "lado_quadrado": lado_quadrado,
        "diametro_circular": diametro_circular,
        "velocidade_ar_entrada": velocidade_ar_entrada,
    }

# ============================================================
# TABELAS DE RECHEIOS - Parte II (Tabelas 1, 2 e 3, p. 56)
# ============================================================

RECHEIOS_FSP = {
    "A": {"A": 0.060, "p": 0.62, "espacamento_mm": 229, "Hf_mm": 914,  "B": 0.3622632e-11, "C": 0.4348e-16},
    "B": {"A": 0.070, "p": 0.62, "espacamento_mm": 305, "Hf_mm": 1219, "B": 0.3622632e-11, "C": 0.4348e-16},
    "C": {"A": 0.092, "p": 0.60, "espacamento_mm": 381, "Hf_mm": 1143, "B": 0.426192e-11,  "C": 0.55338e-16},
    "D": {"A": 0.119, "p": 0.58, "espacamento_mm": 610, "Hf_mm": 1829, "B": 0.426192e-11,  "C": 0.55338e-16},
    "E": {"A": 0.110, "p": 0.46, "espacamento_mm": 610, "Hf_mm": 1509, "B": 0.639288e-11,  "C": 0.5929e-16},
    "F": {"A": 0.100, "p": 0.51, "espacamento_mm": 610, "Hf_mm": 2783, "B": 0.277025e-11,  "C": 0.77669e-16},
    "G": {"A": 0.104, "p": 0.57, "espacamento_mm": 610, "Hf_mm": 2088, "B": 0.426192e-11,  "C": 0.395272e-16},
    "H": {"A": 0.127, "p": 0.47, "espacamento_mm": 610, "Hf_mm": 1109, "B": 0.799110e-11,  "C": 1.0277e-16},
    "I": {"A": 0.135, "p": 0.57, "espacamento_mm": 610, "Hf_mm": 1372, "B": 0.5540496e-11, "C": 0.632435e-16},
    "J": {"A": 0.103, "p": 0.54, "espacamento_mm": 610, "Hf_mm": 2088, "B": 0.426192e-11,  "C": 0.395272e-16},
}

RECHEIOS_SSP = {
    "PN-1":  {"tipo": "TSB",             "lambda": 0.295, "m": 0.50, "delta_pv": {(4882, 0.9144): 8.86,  (4882, 1.8288): 6.56,  (9765, 0.9144): 11.48, (9765, 1.8288): 8.53}},
    "PN-2":  {"tipo": "TSB",             "lambda": 0.236, "m": 0.47, "delta_pv": {(4882, 0.9144): 6.23,  (4882, 1.8288): 5.25,  (9765, 0.9144): 9.19,  (9765, 1.8288): 6.89}},
    "PN-3":  {"tipo": "FAS",             "lambda": 0.288, "m": 0.70, "delta_pv": {(4882, 0.9144): 2.296, (4882, 1.8288): 1.804, (9765, 0.9144): 3.28,  (9765, 1.8288): 2.29}},
    "PN-4":  {"tipo": "FAS",             "lambda": 0.459, "m": 0.73, "delta_pv": {(4882, 0.9144): 2.952, (4882, 1.8288): 2.297, (9765, 0.9144): 3.94,  (9765, 1.8288): 3.28}},
    "PN-5":  {"tipo": "TSB (invertida)", "lambda": 0.276, "m": 0.49, "delta_pv": {(4882, 0.9144): 11.15, (4882, 1.8288): 8.86,  (9765, 0.9144): 16.73, (9765, 1.8288): 11.81}},
    "PN-6":  {"tipo": "CAS",             "lambda": 0.689, "m": 0.69, "delta_pv": {(4882, 0.9144): 10.50, (4882, 1.8288): 8.86,  (9765, 0.9144): 12.47, (9765, 1.8288): 10.17}},
    "PN-7":  {"tipo": "CAS",             "lambda": 0.360, "m": 0.66, "delta_pv": {(4882, 0.9144): 3.281, (4882, 1.8288): 1.64,  (9765, 0.9144): 5.25,  (9765, 1.8288): 2.62}},
    "PN-8":  {"tipo": "CAS",             "lambda": 0.558, "m": 0.58, "delta_pv": {(4882, 0.9144): 14.44, (4882, 1.8288): 13.45, (9765, 0.9144): 16.73, (9765, 1.8288): 15.75}},
    "PN-9":  {"tipo": "TSB",             "lambda": 0.243, "m": 0.52, "delta_pv": {(4882, 0.9144): 3.937, (4882, 1.8288): 2.952, (9765, 0.9144): 6.56,  (9765, 1.8288): 4.26}},
    "PN-10": {"tipo": "AL",              "lambda": 0.666, "m": 0.70, "delta_pv": {(4882, 0.9144): 8.853, (4882, 1.8288): 8.202, (9765, 0.9144): 10.17, (9765, 1.8288): 9.84}},
    "PN-11": {"tipo": "AL",              "lambda": 1.152, "m": 0.66, "delta_pv": {(4882, 0.9144): 34.45, (4882, 1.8288): 31.17, (9765, 0.9144): 39.37, (9765, 1.8288): 34.45}},
    "PN-12": {"tipo": "AL",              "lambda": 0.331, "m": 0.63, "delta_pv": {(4882, 0.9144): 9.514, (4882, 1.8288): 7.55,  (9765, 0.9144): 11.81, (9765, 1.8288): 8.53}},
    "PN-13": {"tipo": "RSB",             "lambda": 0.282, "m": 0.52, "delta_pv": {(4882, 0.9144): 8.202, (4882, 1.8288): 6.23,  (9765, 0.9144): 10.17, (9765, 1.8288): 8.86}},
    "PN-14": {"tipo": "CAS",             "lambda": 1.010, "m": 0.80, "delta_pv": {(4882, 0.9144): 29.53, (4882, 1.8288): 26.25, (9765, 0.9144): 29.53, (9765, 1.8288): 29.53}},
    "PN-15": {"tipo": "CAS",             "lambda": 0.814, "m": 0.79, "delta_pv": {(4882, 0.9144): 35.43, (4882, 1.8288): 32.81, (9765, 0.9144): 37.73, (9765, 1.8288): 36.09}},
    "PN-16": {"tipo": "CTP",             "lambda": 0.990, "m": 0.45, "delta_pv": None},
}


# ============================================================
# 3. RECHEIO, ALTURA EMPACOTADA E PERDA DE CARGA - Parte II
# ============================================================

def obter_delta_pv_ssp(codigo_recheio, L, v1, metodo="mais_proximo"):
    """
    Obtém Δpv (pressões dinâmicas perdidas por metro) da Tabela 3 (Parte II, p. 56)
    a partir da carga de água L [kg/(h.m²)] e velocidade do ar v1 [m/s].

    Métodos:
      - 'mais_proximo': escolhe o ponto tabelado mais próximo (procedimento do artigo, p. 57).
      - 'interpolacao': interpolação bilinear entre L=(4882, 9765) e v=(0.9144, 1.8288),
        limitada aos extremos da tabela para evitar extrapolação.
    """
    codigo = codigo_recheio.upper()
    if codigo not in RECHEIOS_SSP:
        raise ValueError(f"Recheio SSP '{codigo_recheio}' não encontrado na Tabela 3.")

    tabela = RECHEIOS_SSP[codigo]["delta_pv"]
    if tabela is None:
        return None, f"Tabela 3 não possui dados de Δpv para {codigo}."

    L1, L2 = 4882.0, 9765.0
    v_min, v_max = 0.9144, 1.8288

    if metodo == "mais_proximo":
        L_ref = L1 if abs(L - L1) <= abs(L - L2) else L2
        v_ref = v_min if abs(v1 - v_min) <= abs(v1 - v_max) else v_max
        dpv = tabela[(int(L_ref), v_ref)]
        obs = f"Tabela 3 (ponto mais próximo: L={L_ref:.0f} kg/h·m², v={v_ref:.4f} m/s)"
        return dpv, obs

    if metodo == "interpolacao":
        L_c = min(max(L, L1), L2)
        v_c = min(max(v1, v_min), v_max)
        tL = (L_c - L1) / (L2 - L1)
        tv = (v_c - v_min) / (v_max - v_min)

        q11 = tabela[(int(L1), v_min)]
        q12 = tabela[(int(L1), v_max)]
        q21 = tabela[(int(L2), v_min)]
        q22 = tabela[(int(L2), v_max)]

        dpv = (
            q11 * (1.0 - tL) * (1.0 - tv)
            + q12 * (1.0 - tL) * tv
            + q21 * tL * (1.0 - tv)
            + q22 * tL * tv
        )
        limites = []
        if L < L1 or L > L2:
            limites.append(f"L limitado a {L_c:.0f}")
        if v1 < v_min or v1 > v_max:
            limites.append(f"v limitado a {v_c:.4f} m/s")
        if limites:
            obs = f"Tabela 3 (interpolação bilinear; {', '.join(limites)})"
        else:
            obs = f"Tabela 3 (interpolação bilinear em L={L:.0f}, v={v1:.3f} m/s)"
        return dpv, obs

    raise ValueError("metodo deve ser 'mais_proximo' ou 'interpolacao'.")


def dimensionar_recheio_ssp(
    codigo_recheio,
    ntu,
    razao_L_G,
    delta_pv=None,
    v1=None,
    rho_entrada=None,
    L=None,
    metodo_delta_pv="mais_proximo",
):
    """
    Dimensiona recheios do segundo conjunto (SSP - Eq. 4 e Eq. 8).
    Se delta_pv for None e L e v1 forem fornecidos, busca automaticamente na Tabela 3.
    """
    codigo = codigo_recheio.upper()
    if codigo not in RECHEIOS_SSP:
        raise ValueError(f"Recheio SSP '{codigo_recheio}' não encontrado na Tabela 3.")

    dados = RECHEIOS_SSP[codigo]
    ka_L = dados["lambda"] * (razao_L_G ** (-dados["m"]))
    altura_ph = ntu / ka_L

    origem_delta_pv = "Não informado"
    dpv_usado = delta_pv

    if dpv_usado is None and L is not None and v1 is not None:
        dpv_usado, origem_delta_pv = obter_delta_pv_ssp(
            codigo, L, v1, metodo=metodo_delta_pv
        )
    elif dpv_usado is not None:
        origem_delta_pv = "Valor manual informado"

    res = {
        "codigo": codigo,
        "tipo": dados["tipo"],
        "lambda": dados["lambda"],
        "m": dados["m"],
        "ka_L": ka_L,
        "altura_ph": altura_ph,
        "delta_pv": dpv_usado,
        "origem_delta_pv": origem_delta_pv,
        "C4": None,
        "delta_p_pa": None,
    }

    if dpv_usado is not None:
        C4 = dpv_usado * altura_ph
        res["C4"] = C4
        if v1 is not None and rho_entrada is not None:
            res["delta_p_pa"] = C4 * 0.5 * rho_entrada * (v1 ** 2)

    return res



def dimensionar_recheio_fsp(
    deck,
    ntu,
    razao_L_G,
    t_agua_entrada,
    L,
    G,
    rho_entrada,
    v1,
):
    """
    Dimensiona recheios de respingo (FSP - Eq. 1, 2, 3, 5 e 6).
    """
    dk = deck.upper()
    if dk not in RECHEIOS_FSP:
        raise ValueError(f"Deck '{deck}' não encontrado nas Tabelas 1 e 2.")

    dados = RECHEIOS_FSP[dk]
    g = 9.81

    # Correção conforme temperatura de entrada da água (Eq. 2a a 2c)
    if t_agua_entrada <= 45.0:
        fator = 0.9
    elif t_agua_entrada < 55.0:
        fator = 1.0
    else:
        fator = 1.1

    ntu_corr = fator * ntu
    nd_exato = (ntu_corr - 0.07) / (dados["A"] * (razao_L_G ** (-dados["p"])))
    nd_inteiro = max(1, math.ceil(nd_exato))

    espacamento_m = dados["espacamento_mm"] / 1000.0
    Hf_m = dados["Hf_mm"] / 1000.0
    altura_ph = nd_inteiro * espacamento_m

    # Perda de carga no recheio (Eq. 5 e 6)
    vc = math.sqrt(
        G ** 2
        + (4.0 / 3.0) * G * 3600.0 * rho_entrada * math.sqrt(2.0 * g * Hf_m)
        + g * ((3600.0 * rho_entrada) ** 2) * Hf_m
    )
    delta_p_mca = nd_inteiro * (1.0812 / rho_entrada) * (
        dados["B"] * (G ** 2)
        + dados["C"] * L * (vc ** 2) * math.sqrt(Hf_m)
    )
    delta_p_pa = delta_p_mca * 9806.65

    # Cabeças dinâmicas adimensionais na base ar (compatível com Eq. 8)
    pressao_dinamica = 0.5 * rho_entrada * (v1 ** 2)
    C4 = delta_p_pa / pressao_dinamica if pressao_dinamica > 0 else 0.0

    return {
        "deck": dk,
        "fator_correcao": fator,
        "ntu_corrigido": ntu_corr,
        "nd_exato": nd_exato,
        "nd_inteiro": nd_inteiro,
        "altura_ph": altura_ph,
        "vc": vc,
        "delta_p_mca": delta_p_mca,
        "delta_p_pa": delta_p_pa,
        "C4": C4,
    }


def altura_total_mdct(altura_recheio, dimensao_vento):
    """
    Estima a altura total da torre em metros (Parte II, Eq. 14).
    """
    return altura_recheio + 1.5 * dimensao_vento

# ============================================================
# 4. VENTILADOR (MDCT) - Parte II, Eq. 15, 16 e p. 58
# ============================================================

def dimensionar_ventilador(
    vazao_agua_hora,
    razao_L_G,
    rho_entrada,
    rho_saida,
    tipo_tiragem="ID",
    delta_p_recheio_pa=None,
    eficiencia_ventilador=0.60,
):
    """
    Calcula vazão volumétrica de ar (m³/min) e potência estimada (hp e kW)
    pela regra prática do artigo (226,5 m³/min por hp; 1 hp ≈ 0,75 kW).

    Como checagem complementar (fora do artigo), se delta_p_recheio_pa for
    informado, estima também a potência de eixo necessária apenas para vencer
    a perda de carga do recheio (desconsiderando eliminador, entrada e saída).
    """
    tipo = tipo_tiragem.upper()
    if tipo not in ("FD", "ID"):
        raise ValueError("tipo_tiragem deve ser 'FD' (forçada) ou 'ID' (induzida).")

    rho_vent = rho_entrada if tipo == "FD" else rho_saida
    Q_m3_min = (vazao_agua_hora / razao_L_G) / (60.0 * rho_vent)
    Q_m3_s = Q_m3_min / 60.0

    potencia_hp = Q_m3_min / 226.5
    potencia_kw = potencia_hp * 0.75

    potencia_kw_recheio = None
    if delta_p_recheio_pa is not None:
        if eficiencia_ventilador <= 0 or eficiencia_ventilador > 1:
            raise ValueError("eficiencia_ventilador deve estar entre 0 e 1.")
        potencia_kw_recheio = (Q_m3_s * delta_p_recheio_pa) / (
            eficiencia_ventilador * 1000.0
        )

    return {
        "tipo_tiragem": tipo,
        "rho_ventilador": rho_vent,
        "Q_m3_min": Q_m3_min,
        "Q_m3_s": Q_m3_s,
        "potencia_hp": potencia_hp,
        "potencia_kw": potencia_kw,
        "potencia_kw_recheio": potencia_kw_recheio,
    }


# ============================================================
# 5. BALANÇO HÍDRICO - Parte II, Eq. 17 a 20
# ============================================================

def balanco_hidrico(
    w_entrada,
    w_saida,
    razao_L_G,
    vazao_agua_hora,
    t_agua_entrada,
    t_agua_saida,
    ciclos_concentracao=5.0,
    perda_arraste_pct=0.2,
):
    """
    Calcula evaporação (E), arraste (W), purga (B) e reposição/make-up (M)
    em % da vazão circulante e em kg/h.
    """
    if ciclos_concentracao <= 1.0:
        raise ValueError("ciclos_concentracao deve ser maior que 1.")

    range_c = t_agua_entrada - t_agua_saida
    E_pct = ((w_saida - w_entrada) / razao_L_G) * 100.0
    E_regra_pct = range_c / 5.56  # regra prática de ~1% por 5,56 °C

    B_teorico_pct = (E_pct / (ciclos_concentracao - 1.0)) - perda_arraste_pct
    alerta = None

    if B_teorico_pct < 0:
        B_pct = 0.0
        M_pct = E_pct + perda_arraste_pct
        alerta = (
            "A perda por arraste (W) já supera a purga necessária para esses ciclos; "
            "B foi limitado a 0 e M ajustado para E + W (Eq. 17)."
        )
    else:
        B_pct = B_teorico_pct
        M_pct = (ciclos_concentracao * E_pct) / (ciclos_concentracao - 1.0)

    return {
        "E_pct": E_pct,
        "E_regra_pct": E_regra_pct,
        "W_pct": perda_arraste_pct,
        "B_pct": B_pct,
        "M_pct": M_pct,
        "E_kgh": vazao_agua_hora * (E_pct / 100.0),
        "W_kgh": vazao_agua_hora * (perda_arraste_pct / 100.0),
        "B_kgh": vazao_agua_hora * (B_pct / 100.0),
        "M_kgh": vazao_agua_hora * (M_pct / 100.0),
        "alerta": alerta,
    }

# ============================================================
# 6. COMPARAÇÃO DE GEOMETRIA: CILÍNDRICA vs. QUADRADA - Parte II, Eq. 14
# ============================================================

def comparar_geometrias_mdct(area_base, altura_recheio, fator_altura=1.5):
    """
    Calcula as dimensões construtivas para torre cilíndrica (circular)
    e quadrada, mantendo a mesma área de piso (A) e altura de recheio (PH).
    Parte II, Eq. (14): H = PH + 1,5 * D_vento.
    """
    # Seção cilíndrica (circular)
    diametro = math.sqrt(4.0 * area_base / math.pi)
    perimetro_circ = math.pi * diametro
    altura_total_circ = altura_recheio + fator_altura * diametro
    area_lat_recheio_circ = perimetro_circ * altura_recheio
    area_lat_total_circ = perimetro_circ * altura_total_circ
    volume_total_circ = area_base * altura_total_circ

    # Seção quadrada (vento perpendicular à face; diagonal como referência)
    lado = math.sqrt(area_base)
    diagonal = lado * math.sqrt(2.0)
    perimetro_quad = 4.0 * lado
    altura_total_quad = altura_recheio + fator_altura * lado
    altura_total_quad_diag = altura_recheio + fator_altura * diagonal
    area_lat_recheio_quad = perimetro_quad * altura_recheio
    area_lat_total_quad = perimetro_quad * altura_total_quad
    volume_total_quad = area_base * altura_total_quad

    return {
        "area_base": area_base,
        "altura_recheio": altura_recheio,
        "volume_recheio": area_base * altura_recheio,
        "cilindrica": {
            "dimensao_vento": diametro,
            "perimetro": perimetro_circ,
            "altura_total": altura_total_circ,
            "area_lat_recheio": area_lat_recheio_circ,
            "area_lat_total": area_lat_total_circ,
            "volume_total": volume_total_circ,
            "esbeltez": altura_total_circ / diametro,
        },
        "quadrada": {
            "dimensao_vento": lado,
            "diagonal": diagonal,
            "perimetro": perimetro_quad,
            "altura_total": altura_total_quad,
            "altura_total_diagonal": altura_total_quad_diag,
            "area_lat_recheio": area_lat_recheio_quad,
            "area_lat_total": area_lat_total_quad,
            "volume_total": volume_total_quad,
            "esbeltez": altura_total_quad / lado,
        },
    }


