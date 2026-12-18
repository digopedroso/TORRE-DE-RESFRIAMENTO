from psicrometria import entalpia_ar_saturado


def forca_motriz_merkel(
    temperatura_agua,
    entalpia_ar,
    pressao_total=1.01325
):
    """
    Calcula a diferença entre a entalpia
    do ar saturado na temperatura da água
    e a entalpia real do ar.

    Resultado em kJ/kg de ar seco.
    """

    entalpia_saturada = entalpia_ar_saturado(
        temperatura_agua,
        pressao_total
    )

    diferenca = entalpia_saturada - entalpia_ar

    return diferenca

def entalpia_ar_operacao(
    entalpia_ar_entrada,
    razao_L_G,
    temperatura_agua,
    temperatura_agua_saida
):
    cp_agua = 4.186

    entalpia_ar = (
        entalpia_ar_entrada
        + razao_L_G * cp_agua
        * (temperatura_agua - temperatura_agua_saida)
    )

    return entalpia_ar
