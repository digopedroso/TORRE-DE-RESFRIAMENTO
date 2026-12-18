
import math


def pressao_saturacao_agua(temperatura_c):
    """
    Calcula a pressão de vapor de saturação da água.

    Entrada:
        temperatura_c: temperatura em graus Celsius

    Saída:
        pressão de saturação em bar
    """

    # Conversão de Celsius para Kelvin
    T = temperatura_c + 273.15

    # Constantes da equação do artigo
    C8 = -5800.2206
    C9 = 1.3914993
    C10 = -0.048640239
    C11 = 0.41764768e-4
    C12 = -0.14452093e-7
    C13 = 6.5459673

    # Equação de pressão de vapor de saturação
    expoente = (
        C8 / T
        + C9
        + C10 * T
        + C11 * T**2
        + C12 * T**3
        + C13 * math.log(T)
    )

    Pws = math.exp(expoente) / 100000

    return Pws


def razao_umidade_saturada(temperatura_c, pressao_total=1.01325):
    """
    Calcula a razão de umidade do ar saturado.

    Resultado em kg de água / kg de ar seco.
    """

    pws = pressao_saturacao_agua(temperatura_c)

    ws = 0.62198 * pws / (pressao_total - pws)

    return ws


def razao_umidade_ar(bulbo_seco, bulbo_umido, pressao_total=1.01325):
    """
    Calcula a razão de umidade do ar a partir
    das temperaturas de bulbo seco e úmido.
    """

    if bulbo_umido > bulbo_seco:
        raise ValueError("O bulbo úmido não pode ser maior que o bulbo seco.")

    ws = razao_umidade_saturada(bulbo_umido, pressao_total)

    numerador = (
        (2501 - 2.381 * bulbo_umido) * ws
        - (bulbo_seco - bulbo_umido)
    )

    denominador = (
        2501 + 1.805 * bulbo_seco - 4.186 * bulbo_umido
    )

    w = numerador / denominador

    return w


def pressao_parcial_vapor(razao_umidade, pressao_total=1.01325):
    """
    Calcula a pressão parcial real do vapor de água.
    """

    pv = pressao_total * razao_umidade / (0.62198 + razao_umidade)

    return pv


def umidade_relativa(bulbo_seco, razao_umidade, pressao_total=1.01325):
    """
    Calcula a umidade relativa do ar.
    Resultado em porcentagem.
    """

    pv = pressao_parcial_vapor(razao_umidade, pressao_total)

    pws = pressao_saturacao_agua(bulbo_seco)

    ur = (pv / pws) * 100

    return ur


def entalpia_ar_umido(bulbo_seco, razao_umidade):
    """
    Calcula a entalpia do ar úmido.

    Resultado em kJ/kg de ar seco.
    """

    entalpia = (
        1.004 * bulbo_seco
        + razao_umidade * (2501 + 1.805 * bulbo_seco)
    )

    return entalpia


def entalpia_ar_saturado(temperatura_c, pressao_total=1.01325):
    """
    Calcula a entalpia do ar saturado em determinada temperatura.

    Resultado em kJ/kg de ar seco.
    """

    # Razão de umidade na condição de saturação
    ws = razao_umidade_saturada(temperatura_c, pressao_total)

    # Entalpia do ar saturado
    entalpia = (
        1.004 * temperatura_c
        + ws * (2501 + 1.805 * temperatura_c)
    )

    return entalpia


def massa_especifica_ar_umido(
    temperatura_c,
    razao_umidade,
    pressao_total=1.01325
):
    """
    Calcula a massa específica do ar úmido.

    Entradas:
        temperatura_c: temperatura de bulbo seco em °C
        razao_umidade: kg de água / kg de ar seco
        pressao_total: pressão atmosférica em bar

    Saída:
        massa específica em kg/m³
    """

    # Constante específica do ar seco
    R_ar = 0.287055  # kPa.m³/(kg.K)

    # Conversões de unidades
    temperatura_k = temperatura_c + 273.15
    pressao_kpa = pressao_total * 100

    # Equação da massa específica do ar úmido
    densidade = (
        pressao_kpa
        / (
            R_ar
            * temperatura_k
            * (1 + 1.6078 * razao_umidade)
        )
    )

    return densidade

