import math
import matplotlib.pyplot as plt

import merkel
from merkel import entalpia_ar_operacao, forca_motriz_merkel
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
    definir_cargas_mdct,
    geometria_base_mdct,
    dimensionar_recheio_ssp,
    dimensionar_recheio_fsp,
    altura_total_mdct,
    dimensionar_ventilador,
    balanco_hidrico,
    comparar_geometrias_mdct,
)






# ============================================================
# CONFIGURAÇÃO VISUAL DO TERMINAL
# ============================================================

# Cores ANSI para destacar as categorias de informação na saída.
# Se o terminal não reconhecer as cores, o cálculo continuará normal.
RESET = "\033[0m"
AZUL = "\033[94m"
VERDE = "\033[92m"
AMARELO = "\033[93m"
ROXO = "\033[95m"
NEGRITO = "\033[1m"
CINZA = "\033[90m"


def titulo(texto):
    """Exibe um título de seção."""
    print(f"\n{NEGRITO}{AZUL}{'=' * 64}")
    print(f"{texto.center(64)}")
    print(f"{'=' * 64}{RESET}")


def subtitulo(texto):
    """Exibe um subtítulo."""
    print(f"\n{NEGRITO}{texto}{RESET}")
    print("-" * 64)


def entrada(texto):
    """Identifica dados informados pelo usuário."""
    print(f"{AZUL}{texto}{RESET}")


def hipotese(texto):
    """Identifica hipóteses e parâmetros provisórios."""
    print(f"{AMARELO}{texto}{RESET}")


def resultado(texto):
    """Identifica valores calculados."""
    print(f"{VERDE}{texto}{RESET}")


def constante(texto):
    """Identifica constantes e propriedades adotadas."""
    print(f"{ROXO}{texto}{RESET}")


# ============================================================
# 1. DADOS DE ENTRADA
#    Valores definidos pelo usuário para cada simulação.
# ============================================================

# Condições psicrométricas do ar de entrada
bulbo_seco = 29.3                 # °C
bulbo_umido = 26.0                # °C
pressao_atmosferica = 1.01325     # bar

# Condições térmicas da água
temperatura_agua_entrada = 35.0   # °C
temperatura_agua_saida = 29.075     # °C

# Vazão volumétrica de água
vazao_volumetrica_agua = 0.0005556    # m³/s (2 L/s)


# ============================================================
# 2. HIPÓTESES E PARÂMETROS PROVISÓRIOS DE PROJETO
#    Devem ser revistos conforme o avanço do dimensionamento.
# ============================================================

# Aproximação: ar na saída considerado saturado e em temperatura
# igual à média entre as temperaturas de entrada e saída da água.
temperatura_ar_saida = (
    temperatura_agua_entrada + temperatura_agua_saida
) / 2

# Estimativa da temperatura de saída da água pela relação
# empírica apresentada no artigo de Mohiuddin e Kant.
temperatura_agua_saida_estimativa_artigo = (
    temperatura_agua_entrada
    + 2 * bulbo_umido
    + bulbo_seco
) / 4

# Carga hidráulica adotada provisoriamente para calcular a área.
carga_hidraulica_projeto = 7000.0  # kg/(h.m²)

# Áreas usadas apenas para comparação paramétrica.
areas_transversais = [0.10, 0.25, 0.50, 0.75, 1.00]  # m²

# None usa a regra automática da Parte II (L=12000 / máx. G=7800).
# Para testar um valor fixo, troque None por um número (ex.: 7000.0).
carga_hidraulica_manual = None

# Recheio a testar: "SSP" (Tabela 3: PN-1..PN-16) ou "FSP" (Tabelas 1 e 2: A..J)
conjunto_recheio = "SSP"
codigo_recheio = "PN-11"   # Para testar perda de carga em SSP, ex.: "PN-6" com delta_pv_ssp = 12.47
delta_pv_ssp = 34.45        # Valor da Tabela 3 (L=9765 e v=1.8288 m/s p/ PN-6: 12.47)

# Ventilador e balanço hídrico
tipo_tiragem = "ID"            # "ID" (induzida) ou "FD" (forçada)
eficiencia_ventilador = 0.60   # Adotada apenas para a checagem pela ΔP do recheio
ciclos_concentracao = 5.0      # Usual: 3 a 7
perda_arraste_pct = 0.2        # Usual em MDCT: 0,1 a 0,3 %

# Geometria transversal: "cilindrica", "quadrada" ou "ambas"
geometria_torre = "ambas"


# ============================================================
# 3. CONSTANTES E PROPRIEDADES ADOTADAS
# ============================================================

cp_agua = 4.186       # kJ/(kg.K)
densidade_agua = 994  # kg/m³ (aproximadamente a 35 °C)


# ============================================================
# 4. CÁLCULOS PSICROMÉTRICOS DO AR DE ENTRADA
# ============================================================

w = razao_umidade_ar(
    bulbo_seco,
    bulbo_umido,
    pressao_atmosferica
)

pv = pressao_parcial_vapor(
    w,
    pressao_atmosferica
)

ur = umidade_relativa(
    bulbo_seco,
    w,
    pressao_atmosferica
)

entalpia = entalpia_ar_umido(
    bulbo_seco,
    w
)

# Entalpia do ar saturado a 30 °C (valor de referência).
entalpia_saturada_30 = entalpia_ar_saturado(
    30.0,
    pressao_atmosferica
)

pws_bulbo_umido = pressao_saturacao_agua(bulbo_umido)

ws_bulbo_umido = razao_umidade_saturada(
    bulbo_umido,
    pressao_atmosferica
)

rho_ar_entrada = massa_especifica_ar_umido(
    bulbo_seco,
    w,
    pressao_atmosferica
)

# Propriedades psicrométricas do ar na saída

ws_ar_saida = razao_umidade_saturada(
    temperatura_ar_saida,
    pressao_atmosferica
)

rho_ar_saida = massa_especifica_ar_umido(
    temperatura_ar_saida,
    ws_ar_saida,
    pressao_atmosferica
)


titulo("DIMENSIONAMENTO DA TORRE DE RESFRIAMENTO")

subtitulo("1. DADOS DE ENTRADA")
entrada(f"Bulbo seco do ar:                 {bulbo_seco:.2f} °C")
entrada(f"Bulbo úmido do ar:                {bulbo_umido:.2f} °C")
entrada(f"Pressão atmosférica:              {pressao_atmosferica:.5f} bar")
entrada(f"Temperatura de entrada da água:   {temperatura_agua_entrada:.2f} °C")
entrada(f"Temperatura de saída da água:     {temperatura_agua_saida:.2f} °C")
entrada(f"Vazão volumétrica de água:        {vazao_volumetrica_agua:.6f} m³/s")

subtitulo("2. HIPÓTESES E PARÂMETROS DE PROJETO")
hipotese(f"Temperatura estimada do ar na saída: {temperatura_ar_saida:.2f} °C - valor calculado")
hipotese(f"Carga hidráulica provisória:          {carga_hidraulica_projeto:.2f} kg/(h.m²)")
subtitulo("2.1. ESTIMATIVA DA TEMPERATURA DE SAÍDA DA ÁGUA")
resultado(
    f"Temperatura estimada pelo artigo:     "
    f"{temperatura_agua_saida_estimativa_artigo:.2f} °C - utilizar para calcular o ar na saída!"
)

subtitulo("3. CONSTANTES E PROPRIEDADES")
constante(f"Calor específico da água:             {cp_agua:.3f} kJ/(kg.K)")
constante(f"Densidade da água:                    {densidade_agua:.1f} kg/m³")

subtitulo("4. RESULTADOS PSICROMÉTRICOS")
resultado(f"Razão de umidade:                     {w:.6f} kg/kg ar seco")
resultado(f"Pressão parcial do vapor:             {pv:.5f} bar")
resultado(f"Umidade relativa:                     {ur:.2f} %")
resultado(f"Entalpia do ar de entrada:            {entalpia:.2f} kJ/kg ar seco")
resultado(f"Entalpia do ar saturado a 30 °C:      {entalpia_saturada_30:.2f} kJ/kg ar seco")
print("\nPROPRIEDADES PSICROMÉTRICAS DO AR")
print("---------------------------------")
print(f"Temperatura de bulbo seco: {bulbo_seco:.2f} °C")
print(f"Temperatura de bulbo úmido: {bulbo_umido:.2f} °C")
print(f"Pressão atmosférica: {pressao_atmosferica:.5f} bar")
print("---------------------------------")
print(f"Pressão de saturação na temperatura de bulbo úmido: {pws_bulbo_umido:.5f} bar")
print(f"Razão de umidade do ar: {w:.6f} kg/kg ar seco")
print(f"Razão de umidade saturada no bulbo úmido: {ws_bulbo_umido:.6f} kg/kg ar seco")
print(f"Pressão parcial do vapor: {pv:.5f} bar")
print(f"Umidade relativa: {ur:.2f} %")
print(f"Entalpia do ar úmido: {entalpia:.2f} kJ/kg ar seco")
print(f"Massa específica do ar úmido: {rho_ar_entrada:.4f} kg/m³")
print("\nPROPRIEDADES DO AR NA SAÍDA")
print("---------------------------------")
print(f"Temperatura estimada: {temperatura_ar_saida:.2f} °C")
print(f"Razão de umidade saturada: {ws_ar_saida:.6f} kg/kg ar seco")
print(f"Massa específica do ar úmido: {rho_ar_saida:.4f} kg/m³")
print("---------------------------------")
print("---------------------------------")

# ============================================================
# 5. BALANÇO ENERGÉTICO DA TORRE
# ============================================================

entalpia_ar_entrada = entalpia

entalpia_ar_saida = entalpia_ar_saturado(
    temperatura_ar_saida,
    pressao_atmosferica
)

razao_L_G = (
    entalpia_ar_saida - entalpia_ar_entrada
) / (
    cp_agua
    * (temperatura_agua_entrada - temperatura_agua_saida)
)

subtitulo("5. BALANÇO ENERGÉTICO")
resultado(f"Temperatura estimada do ar na saída: {temperatura_ar_saida:.2f} °C")
resultado(f"Entalpia do ar na saída:             {entalpia_ar_saida:.2f} kJ/kg ar seco")
resultado(f"Razão mássica L/G:                   {razao_L_G:.4f}")


# ============================================================
# 6. ANÁLISE DA FORÇA MOTRIZ AO LONGO DA TORRE
# ============================================================

# Pontos linkados diretamente à faixa real de operação (0.0 = saída fria | 1.0 = entrada quente)
pontos_operacao = [
    (0.0, "Saída água (base)"),
    (0.1, "Tchebyshev (0.1)"),
    (0.4, "Tchebyshev (0.4)"),
    (0.5, "Meio da torre"),
    (0.6, "Tchebyshev (0.6)"),
    (0.9, "Tchebyshev (0.9)"),
    (1.0, "Entrada água (topo)"),
]

temperaturas = []
entalpias_operacao = []
entalpias_saturacao = []
forcas_motrizes = []

subtitulo("6. ANÁLISE AO LONGO DA TORRE")
print(f"{'Pos. / Referência':<21} | {'T água (°C)':>11} | {'i_a (kJ/kg)':>11} | {'i_s (kJ/kg)':>11} | {'Δi (kJ/kg)':>10}")
print("-" * 76)

for pos, referencia in pontos_operacao:

    # Temperatura da água calculada a partir dos limites reais de operação
    temperatura = temperatura_agua_saida + pos * (
        temperatura_agua_entrada - temperatura_agua_saida
    )

    # Entalpia real do ar na linha de operação
    ia = entalpia_ar_operacao(
        entalpia_ar_entrada,
        razao_L_G,
        temperatura,
        temperatura_agua_saida
    )

    # Entalpia do ar saturado na temperatura local da água
    i_s = entalpia_ar_saturado(
        temperatura,
        pressao_atmosferica
    )

    # Força motriz de transferência de massa e calor
    delta_i = i_s - ia

    # Guarda nas listas usadas pelo gráfico da Seção 7
    temperaturas.append(temperatura)
    entalpias_operacao.append(ia)
    entalpias_saturacao.append(i_s)
    forcas_motrizes.append(delta_i)

    resultado(
        f"{referencia:<21} | {temperatura:11.2f} | {ia:11.2f} | {i_s:11.2f} | {delta_i:10.2f}"
    )

print("-" * 76)

# Identificação automática da menor força motriz (ponto mais crítico / pinch)
delta_min = min(forcas_motrizes)
idx_min = forcas_motrizes.index(delta_min)
resultado(
    f"Menor força motriz: {delta_min:.2f} kJ/kg em T = {temperaturas[idx_min]:.2f} °C "
    f"({pontos_operacao[idx_min][1]})"
)

if delta_min <= 0:
    hipotese(
        "ALERTA: Cruzamento térmico detectado (Δi <= 0). "
        "Reduza L/G (mais ar) ou reveja as temperaturas."
    )


# ============================================================
# 7. GRÁFICO DA LINHA DE OPERAÇÃO E DA CURVA DE SATURAÇÃO
# ============================================================

plt.figure(figsize=(9, 6))

plt.plot(
    temperaturas,
    entalpias_operacao,
    marker="o",
    label="Linha de operação do ar"
)

plt.plot(
    temperaturas,
    entalpias_saturacao,
    marker="s",
    label="Entalpia do ar saturado"
)

plt.xlabel("Temperatura da água (°C)")
plt.ylabel("Entalpia (kJ/kg de ar seco)")
plt.title("Linha de operação e curva de saturação")
plt.grid(True)
plt.legend()
plt.tight_layout()
plt.show()


# ============================================================
# 8. INTEGRAÇÃO DE MERKEL PELO MÉTODO DE TCHEBYCHEV
# ============================================================

posicoes = [0.1, 0.4, 0.6, 0.9]
deltas = []

subtitulo("7. MÉTODO DE TCHEBYCHEV")
print(f"{'Posição':>12} | {'T água (°C)':>14} | {'Força motriz':>14}")
print("-" * 47)

for posicao in posicoes:

    # Temperatura da água no ponto de integração
    temperatura = (
        temperatura_agua_saida
        + posicao * (
            temperatura_agua_entrada - temperatura_agua_saida
        )
    )

    # Entalpia real do ar
    ia = entalpia_ar_operacao(
        entalpia_ar_entrada,
        razao_L_G,
        temperatura,
        temperatura_agua_saida
    )

    # Entalpia do ar saturado
    i_s = entalpia_ar_saturado(
        temperatura,
        pressao_atmosferica
    )

    delta_i = i_s - ia
    deltas.append(delta_i)

    resultado(
        f"{posicao:12.2f} | {temperatura:14.2f} | {delta_i:14.2f}"
    )

integral_merkel = (
    cp_agua
    * (temperatura_agua_entrada - temperatura_agua_saida)
    / 4
    * sum(1 / delta for delta in deltas)
)

resultado(f"Característica da torre KaV/L: {integral_merkel:.4f}")


# ============================================================
# 9. VAZÕES MÁSSICAS E CARGA TÉRMICA
# ============================================================

vazao_massica_agua = (
    vazao_volumetrica_agua * densidade_agua
)

vazao_massica_ar = (
    vazao_massica_agua / razao_L_G
)

carga_termica = (
    vazao_massica_agua
    * cp_agua
    * (temperatura_agua_entrada - temperatura_agua_saida)
)

subtitulo("8. VAZÕES E CARGA TÉRMICA")
resultado(f"Vazão mássica de água:               {vazao_massica_agua:.4f} kg/s")
resultado(f"Vazão mássica de ar seco:            {vazao_massica_ar:.4f} kg/s")
resultado(f"Carga térmica:                       {carga_termica:.2f} kW")


# ============================================================
# 10. ANÁLISE PARAMÉTRICA DA ÁREA TRANSVERSAL
# ============================================================

vazao_agua_hora = vazao_massica_agua * 3600

subtitulo("9. ANÁLISE PARAMÉTRICA DA ÁREA TRANSVERSAL")
print(f"{'Área (m²)':>14} | {'Carga hidráulica (kg/h.m²)':>29}")
print("-" * 47)

for area in areas_transversais:

    carga_hidraulica = vazao_agua_hora / area

    resultado(f"{area:14.2f} | {carga_hidraulica:29.2f}")


# ============================================================
# 11. DIMENSIONAMENTO DA ÁREA DE PISO DA TORRE
# ============================================================

# Equação 12 do artigo: área calculada pela vazão de água
area_piso = vazao_agua_hora / carga_hidraulica_projeto

# Equação 13 do artigo: área calculada pela carga térmica
carga_termica_hora = carga_termica * 3600

area_piso_termica = (
    carga_termica_hora
    / (
        carga_hidraulica_projeto
        * cp_agua
        * (temperatura_agua_entrada - temperatura_agua_saida)
    )
)

# Diâmetro equivalente caso a torre tenha seção circular
diametro_torre = math.sqrt(4 * area_piso / math.pi)

subtitulo("10. DIMENSIONAMENTO DA ÁREA DE PISO")
hipotese(f"Carga hidráulica adotada:             {carga_hidraulica_projeto:.2f} kg/(h.m²)")
resultado(f"Vazão de água:                       {vazao_agua_hora:.2f} kg/h")
resultado(f"Área pela Equação 12:                {area_piso:.4f} m²")
resultado(f"Área pela Equação 13:                {area_piso_termica:.4f} m²")
resultado(f"Diâmetro equivalente circular:       {diametro_torre:.3f} m")


# ============================================================
# 12. DIMENSIONAMENTO - ETAPA 1: CARGAS E GEOMETRIA DA BASE
# ============================================================

carga_L, carga_G, alertas_carga = definir_cargas_mdct(
    razao_L_G,
    L_manual=carga_hidraulica_manual,
)

geom = geometria_base_mdct(
    vazao_agua_hora,
    carga_termica,
    carga_L,
    cp_agua,
    temperatura_agua_entrada,
    temperatura_agua_saida,
    vazao_massica_ar,
    rho_ar_entrada,
)

subtitulo("11. CARGAS E GEOMETRIA DA BASE (MDCT)")
resultado(f"Carga de água (L):                    {carga_L:.2f} kg/(h.m²)")
resultado(f"Carga de ar (G):                      {carga_G:.2f} kg/(h.m²)")
resultado(f"Área pela Eq. 12:                     {geom['area_eq12']:.4f} m²")
resultado(f"Área pela Eq. 13:                     {geom['area_eq13']:.4f} m²")
resultado(f"Lado equivalente (quadrada):          {geom['lado_quadrado']:.3f} m")
resultado(f"Diâmetro equivalente (circular):      {geom['diametro_circular']:.3f} m")
resultado(f"Velocidade do ar na entrada (v1):     {geom['velocidade_ar_entrada']:.3f} m/s")

for alerta in alertas_carga:
    hipotese(f"ALERTA: {alerta}")

# ============================================================
# 13. DIMENSIONAMENTO - ETAPA 2: RECHEIO, ALTURA E PERDA DE CARGA
# ============================================================

subtitulo("12. RECHEIO, ALTURA E PERDA DE CARGA")

if conjunto_recheio.upper() == "SSP":
    rec = dimensionar_recheio_ssp(
        codigo_recheio,
        integral_merkel,
        razao_L_G,
        delta_pv=delta_pv_ssp,
        v1=geom["velocidade_ar_entrada"],
        rho_entrada=rho_ar_entrada,
    )
    volume_recheio = geom["area_eq12"] * rec["altura_ph"]

    hipotese(f"Recheio SSP selecionado:              {rec['codigo']} ({rec['tipo']})")
    resultado(f"Coeficiente volumétrico (Ka/L):       {rec['ka_L']:.4f} m⁻¹")
    resultado(f"Altura do recheio (PH):               {rec['altura_ph']:.3f} m")
    resultado(f"Volume de recheio:                    {volume_recheio:.4f} m³")
    if rec["delta_p_pa"] is not None:
        resultado(f"Pressões dinâmicas (C4):              {rec['C4']:.2f}")
        resultado(f"Perda de carga no recheio (ΔP):       {rec['delta_p_pa']:.2f} Pa")
    else:
        hipotese("Perda de carga não calculada (informe delta_pv da Tabela 3).")
else:
    rec = dimensionar_recheio_fsp(
        codigo_recheio,
        integral_merkel,
        razao_L_G,
        temperatura_agua_entrada,
        carga_L,
        carga_G,
        rho_ar_entrada,
        geom["velocidade_ar_entrada"],
    )
    volume_recheio = geom["area_eq12"] * rec["altura_ph"]

    hipotese(f"Recheio FSP selecionado:              Deck {rec['deck']}")
    resultado(f"Fator de correção (Eq. 2):            {rec['fator_correcao']:.2f}")
    resultado(f"KaV/L corrigido:                      {rec['ntu_corrigido']:.4f}")
    resultado(f"Número de decks (ND):                 {rec['nd_inteiro']} (exato: {rec['nd_exato']:.2f})")
    resultado(f"Altura do recheio (PH):               {rec['altura_ph']:.3f} m")
    resultado(f"Volume de recheio:                    {volume_recheio:.4f} m³")
    resultado(f"Perda de carga no recheio (ΔP):       {rec['delta_p_pa']:.2f} Pa ({rec['delta_p_mca']:.5f} m.c.a.)")
    resultado(f"Pressões dinâmicas (C4):              {rec['C4']:.2f}")

# Comparação geométrica (Eq. 14 - mesma área de piso e altura de recheio)
geom_comp = comparar_geometrias_mdct(geom["area_eq12"], rec["altura_ph"])
c = geom_comp["cilindrica"]
q = geom_comp["quadrada"]

subtitulo("12.1. GEOMETRIA CONSTRUTIVA (EQ. 14 - MESMA ÁREA E PH)")
escolha = geometria_torre.lower()

if escolha == "ambas":
    print(f"{'Parâmetro':<28} | {'Cilíndrica':>12} | {'Quadrada':>12}")
    print("-" * 58)
    resultado(f"{'Dimensão D_vento (m)':<28} | {c['dimensao_vento']:12.3f} | {q['dimensao_vento']:12.3f}")
    resultado(f"{'Perímetro (m)':<28} | {c['perimetro']:12.3f} | {q['perimetro']:12.3f}")
    resultado(f"{'Altura total Eq. 14 (m)':<28} | {c['altura_total']:12.3f} | {q['altura_total']:12.3f}")
    resultado(f"{'Área lateral recheio (m²)':<28} | {c['area_lat_recheio']:12.3f} | {q['area_lat_recheio']:12.3f}")
    resultado(f"{'Área lateral total (m²)':<28} | {c['area_lat_total']:12.3f} | {q['area_lat_total']:12.3f}")
    resultado(f"{'Volume interno total (m³)':<28} | {c['volume_total']:12.4f} | {q['volume_total']:12.4f}")
    resultado(f"{'Esbeltez (H / D_vento)':<28} | {c['esbeltez']:12.2f} | {q['esbeltez']:12.2f}")
    hipotese(
        f"Obs.: se o vento incidir na diagonal da quadrada "
        f"(d = {q['diagonal']:.3f} m), H = {q['altura_total_diagonal']:.3f} m."
    )
    altura_total = q["altura_total"]
elif escolha == "quadrada":
    dimensao_vento = q["dimensao_vento"]
    altura_total = q["altura_total"]
    hipotese("Geometria selecionada:                Quadrada (vento perp. à face)")
    resultado(f"Lado da seção (D_vento):              {q['dimensao_vento']:.3f} m (diagonal: {q['diagonal']:.3f} m)")
    resultado(f"Perímetro:                            {q['perimetro']:.3f} m")
    resultado(f"Altura total Eq. 14 (pelo lado):      {q['altura_total']:.3f} m")
    hipotese(f"Altura total se vento na diagonal:    {q['altura_total_diagonal']:.3f} m")
    resultado(f"Área lateral do recheio:              {q['area_lat_recheio']:.3f} m²")
    resultado(f"Área lateral total da carcaça:        {q['area_lat_total']:.3f} m²")
    resultado(f"Volume interno total:                 {q['volume_total']:.4f} m³")
    resultado(f"Esbeltez (H / lado):                  {q['esbeltez']:.2f}")
elif escolha == "cilindrica":
    dimensao_vento = c["dimensao_vento"]
    altura_total = c["altura_total"]
    hipotese("Geometria selecionada:                Cilíndrica (circular)")
    resultado(f"Diâmetro (D_vento):                   {c['dimensao_vento']:.3f} m")
    resultado(f"Perímetro:                            {c['perimetro']:.3f} m")
    resultado(f"Altura total Eq. 14:                  {c['altura_total']:.3f} m")
    resultado(f"Área lateral do recheio:              {c['area_lat_recheio']:.3f} m²")
    resultado(f"Área lateral total da carcaça:        {c['area_lat_total']:.3f} m²")
    resultado(f"Volume interno total:                 {c['volume_total']:.4f} m³")
    resultado(f"Esbeltez (H / diâmetro):              {c['esbeltez']:.2f}")
else:
    raise ValueError("geometria_torre deve ser 'cilindrica', 'quadrada' ou 'ambas'.")



# ============================================================
# FIM DOS CÁLCULOS ATUALMENTE IMPLEMENTADOS
# ============================================================


# ============================================================
# 14. DIMENSIONAMENTO - ETAPA 3: VENTILADOR E BALANÇO HÍDRICO
# ============================================================

vent = dimensionar_ventilador(
    vazao_agua_hora,
    razao_L_G,
    rho_ar_entrada,
    rho_ar_saida,
    tipo_tiragem=tipo_tiragem,
    delta_p_recheio_pa=rec["delta_p_pa"],
    eficiencia_ventilador=eficiencia_ventilador,
)

agua = balanco_hidrico(
    w,
    ws_ar_saida,
    razao_L_G,
    vazao_agua_hora,
    temperatura_agua_entrada,
    temperatura_agua_saida,
    ciclos_concentracao=ciclos_concentracao,
    perda_arraste_pct=perda_arraste_pct,
)

subtitulo("13. VENTILADOR (MDCT)")
hipotese(f"Tipo de tiragem:                      {vent['tipo_tiragem']}")
resultado(f"Massa específica no ventilador:       {vent['rho_ventilador']:.4f} kg ar seco/m³")
resultado(f"Vazão volumétrica de ar (Q):          {vent['Q_m3_min']:.2f} m³/min ({vent['Q_m3_s']:.3f} m³/s)")
resultado(f"Potência estimada (regra artigo):     {vent['potencia_kw']:.3f} kW ({vent['potencia_hp']:.3f} hp)")
if vent["potencia_kw_recheio"] is not None:
    hipotese(
        f"Checagem só p/ recheio (η={eficiencia_ventilador:.0%}):       "
        f"{vent['potencia_kw_recheio']:.3f} kW"
    )

subtitulo("14. BALANÇO HÍDRICO E INTERNOS")
resultado(f"Evaporação E (Eq. 18):                {agua['E_pct']:.3f} % ({agua['E_kgh']:.2f} kg/h)")
hipotese(f"Evaporação (regra 1% / 5,56 °C):      {agua['E_regra_pct']:.3f} %")
resultado(f"Arraste / vento W:                    {agua['W_pct']:.3f} % ({agua['W_kgh']:.2f} kg/h)")
resultado(f"Purga / Blowdown B (Eq. 20):          {agua['B_pct']:.3f} % ({agua['B_kgh']:.2f} kg/h)")
resultado(f"Reposição / Make-up M (Eq. 19):       {agua['M_pct']:.3f} % ({agua['M_kgh']:.2f} kg/h)")
if agua["alerta"]:
    hipotese(f"NOTA: {agua['alerta']}")
constante("Distribuição indicada (MDCT contra.): Downspray | Eliminador: Celular")

print(f"\n{NEGRITO}{AZUL}{'FIM DA EXECUÇÃO'.center(64)}{RESET}")