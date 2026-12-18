import math
import struct


# ============================================================
# 1. PARÂMETROS CONSTRUTIVOS DO MODELO 3D
# ============================================================

def montar_parametros_3d(
    res,
    geometria="quadrada",
    espessura_parede_mm=6.0,
    altura_bacia_m=0.25,
    altura_plenum_inf_m=0.35,
    altura_aspersao_m=0.18,
    altura_eliminador_m=0.12,
    altura_plenum_sup_min_m=0.15,
):
    """
    Converte os resultados de simular_torre() em cotas físicas (em metros)
    para visualização 3D e geração dos arquivos .STL e .FCMacro.
    """
    geo = geometria.lower()
    if geo not in ("quadrada", "cilindrica"):
        raise ValueError("geometria deve ser 'quadrada' ou 'cilindrica'.")

    geom_base = res["geom_base"]
    geom_comp = res["geom_comp"]
    rec = res["recheio"]
    vent = res["ventilador"]
    term = res["termico"]

    ph = rec["altura_ph"]
    esp = espessura_parede_mm / 1000.0
    tipo_tiragem = vent["tipo_tiragem"]

    if geo == "quadrada":
        dim_interna = geom_base["lado_quadrado"]
        h_eq14 = geom_comp["quadrada"]["altura_total"]
    else:
        dim_interna = geom_base["diametro_circular"]
        h_eq14 = geom_comp["cilindrica"]["altura_total"]

    dim_externa = dim_interna + 2.0 * esp

    # Cotas verticais acumuladas (z = 0 na base da bacia)
    z_bacia_0 = 0.0
    z_bacia_1 = altura_bacia_m

    z_plenum_inf_0 = z_bacia_1
    z_plenum_inf_1 = z_plenum_inf_0 + altura_plenum_inf_m

    z_recheio_0 = z_plenum_inf_1
    z_recheio_1 = z_recheio_0 + ph

    z_aspersao_0 = z_recheio_1
    z_aspersao_1 = z_aspersao_0 + altura_aspersao_m

    z_elim_0 = z_aspersao_1
    z_elim_1 = z_elim_0 + altura_eliminador_m

    h_min_construtivo = z_elim_1 + altura_plenum_sup_min_m
    h_carcaca = max(h_eq14, h_min_construtivo)

    # Bocal preliminar do ventilador (ajustado ao plenum inferior quando FD)
    if tipo_tiragem == "FD":
        diam_vent = min(0.75 * dim_interna, 0.80 * altura_plenum_inf_m)
    else:
        diam_vent = 0.72 * dim_interna
    diam_vent = max(diam_vent, 0.12)
    comp_duto_vent = max(0.25, 0.45 * dim_interna)

    # Diâmetro nominal simplificado dos bocais de água (velocidade ~1,5 m/s)
    q_agua_s = res["entradas"]["vazao_agua_m3h"] / 3600.0
    diam_bocal_agua = max(0.032, math.sqrt(4.0 * q_agua_s / (math.pi * 1.5)))

    return {
        "geometria": geo,
        "tipo_tiragem": tipo_tiragem,
        "dim_interna": dim_interna,
        "dim_externa": dim_externa,
        "espessura_parede": esp,
        "altura_recheio": ph,
        "h_eq14": h_eq14,
        "h_min_construtivo": h_min_construtivo,
        "h_carcaca": h_carcaca,
        "z_bacia": (z_bacia_0, z_bacia_1),
        "z_plenum_inf": (z_plenum_inf_0, z_plenum_inf_1),
        "z_recheio": (z_recheio_0, z_recheio_1),
        "z_aspersao": (z_aspersao_0, z_aspersao_1),
        "z_eliminador": (z_elim_0, z_elim_1),
        "z_plenum_sup": (z_elim_1, h_carcaca),
        "diam_vent": diam_vent,
        "comp_duto_vent": comp_duto_vent,
        "diam_bocal_agua": diam_bocal_agua,
        "codigo_recheio": rec.get("codigo", f"Deck {rec.get('deck', '')}"),
        "carga_termica_kw": term["carga_termica_kw"],
        "vazao_ar_m3min": vent["Q_m3_min"],
    }


# ============================================================
# 2. PRIMITIVAS DE MALHA TRIANGULADA (PYTHON PURO)
# ============================================================

def _triangulos_caixa(x0, x1, y0, y1, z0, z1):
    """Retorna triângulos (v0, v1, v2) com normais externas."""
    v = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 2, 1), (0, 3, 2),  # base (-z)
        (4, 5, 6), (4, 6, 7),  # topo (+z)
        (0, 1, 5), (0, 5, 4),  # frente (-y)
        (2, 3, 7), (2, 7, 6),  # fundo (+y)
        (0, 4, 7), (0, 7, 3),  # esquerda (-x)
        (1, 2, 6), (1, 6, 5),  # direita (+x)
    ]
    return [(v[a], v[b], v[c]) for a, b, c in faces]


def _triangulos_caixa_oca(larg_ext, larg_int, z0, z1):
    """Quatro paredes formando uma carcaça quadrada oca centrada em (0, 0)."""
    he = larg_ext / 2.0
    hi = larg_int / 2.0
    tris = []
    tris += _triangulos_caixa(-he, he, hi, he, z0, z1)
    tris += _triangulos_caixa(-he, he, -he, -hi, z0, z1)
    tris += _triangulos_caixa(hi, he, -hi, hi, z0, z1)
    tris += _triangulos_caixa(-he, -hi, -hi, hi, z0, z1)
    return tris


def _triangulos_cilindro_z(cx, cy, r_inf, r_sup, z0, z1, n_seg=36, fechado=True):
    """Cilindro ou tronco de cone ao longo do eixo Z."""
    tris = []
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * ((i + 1) % n_seg) / n_seg
        p00 = (cx + r_inf * math.cos(a0), cy + r_inf * math.sin(a0), z0)
        p10 = (cx + r_inf * math.cos(a1), cy + r_inf * math.sin(a1), z0)
        p01 = (cx + r_sup * math.cos(a0), cy + r_sup * math.sin(a0), z1)
        p11 = (cx + r_sup * math.cos(a1), cy + r_sup * math.sin(a1), z1)
        tris.append((p00, p10, p11))
        tris.append((p00, p11, p01))
        if fechado:
            if r_inf > 0:
                tris.append(((cx, cy, z0), p10, p00))
            if r_sup > 0:
                tris.append(((cx, cy, z1), p01, p11))
    return tris


def _triangulos_tubo_z(r_ext, r_int, z0, z1, n_seg=36):
    """Casca cilíndrica oca centrada em (0, 0) ao longo de Z."""
    tris = []
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * ((i + 1) % n_seg) / n_seg
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)

        e00, e10 = (r_ext * c0, r_ext * s0, z0), (r_ext * c1, r_ext * s1, z0)
        e01, e11 = (r_ext * c0, r_ext * s0, z1), (r_ext * c1, r_ext * s1, z1)
        i00, i10 = (r_int * c0, r_int * s0, z0), (r_int * c1, r_int * s1, z0)
        i01, i11 = (r_int * c0, r_int * s0, z1), (r_int * c1, r_int * s1, z1)

        tris.append((e00, e10, e11))
        tris.append((e00, e11, e01))
        tris.append((i00, i11, i10))
        tris.append((i00, i01, i11))
        tris.append((e01, e11, i11))
        tris.append((e01, i11, i01))
        tris.append((e00, i10, e10))
        tris.append((e00, i00, i10))
    return tris


def _triangulos_cilindro_x(x0, x1, cy, cz, r, n_seg=28):
    """Cilindro horizontal ao longo do eixo X (ventilador FD e bocais)."""
    tris = []
    for i in range(n_seg):
        a0 = 2.0 * math.pi * i / n_seg
        a1 = 2.0 * math.pi * ((i + 1) % n_seg) / n_seg
        p00 = (x0, cy + r * math.cos(a0), cz + r * math.sin(a0))
        p10 = (x0, cy + r * math.cos(a1), cz + r * math.sin(a1))
        p01 = (x1, cy + r * math.cos(a0), cz + r * math.sin(a0))
        p11 = (x1, cy + r * math.cos(a1), cz + r * math.sin(a1))
        tris.append((p00, p01, p11))
        tris.append((p00, p11, p10))
        tris.append(((x0, cy, cz), p10, p00))
        tris.append(((x1, cy, cz), p01, p11))
    return tris


def construir_componentes_malha(params):
    """
    Constrói os componentes 3D (nome, cor, opacidade padrão e triângulos)
    para a prévia interativa do Plotly e para exportação .STL.
    """
    geo = params["geometria"]
    di = params["dim_interna"]
    de = params["dim_externa"]
    esp = params["espessura_parede"]
    h_carc = params["h_carcaca"]
    zb0, zb1 = params["z_bacia"]
    zp0, zp1 = params["z_plenum_inf"]
    zr0, zr1 = params["z_recheio"]
    za0, za1 = params["z_aspersao"]
    ze0, ze1 = params["z_eliminador"]

    r_ext = de / 2.0
    r_int = di / 2.0
    folga = 0.004

    componentes = []

    if geo == "quadrada":
        tris_carcaca = (
            _triangulos_caixa(-r_ext, r_ext, -r_ext, r_ext, 0.0, esp)
            + _triangulos_caixa_oca(de, di, esp, h_carc)
        )
        tris_agua_bacia = _triangulos_caixa(
            -(r_int - folga), (r_int - folga),
            -(r_int - folga), (r_int - folga),
            esp, zb1,
        )
        tris_recheio = _triangulos_caixa(
            -(r_int - folga), (r_int - folga),
            -(r_int - folga), (r_int - folga),
            zr0, zr1,
        )
        tris_eliminador = _triangulos_caixa(
            -(r_int - folga), (r_int - folga),
            -(r_int - folga), (r_int - folga),
            ze0, ze1,
        )
    else:
        tris_carcaca = (
            _triangulos_cilindro_z(0.0, 0.0, r_ext, r_ext, 0.0, esp)
            + _triangulos_tubo_z(r_ext, r_int, esp, h_carc)
        )
        tris_agua_bacia = _triangulos_cilindro_z(0.0, 0.0, r_int - folga, r_int - folga, esp, zb1)
        tris_recheio = _triangulos_cilindro_z(0.0, 0.0, r_int - folga, r_int - folga, zr0, zr1)
        tris_eliminador = _triangulos_cilindro_z(0.0, 0.0, r_int - folga, r_int - folga, ze0, ze1)

    componentes.append({
        "nome": "Carcaça estrutural",
        "cor": "#7A8B99",
        "opacidade": 0.30,
        "triangulos": tris_carcaca,
    })
    componentes.append({
        "nome": "Bacia de água fria",
        "cor": "#2B7DE9",
        "opacidade": 0.75,
        "triangulos": tris_agua_bacia,
    })
    componentes.append({
        "nome": f"Recheio ({params['codigo_recheio']})",
        "cor": "#2E9F68",
        "opacidade": 0.85,
        "triangulos": tris_recheio,
    })
    componentes.append({
        "nome": "Eliminador de gotas (celular)",
        "cor": "#17A2B8",
        "opacidade": 0.80,
        "triangulos": tris_eliminador,
    })

    # Entrada de água quente / downspray (-X)
    z_asp_med = 0.5 * (za0 + za1)
    r_bocal = params["diam_bocal_agua"] / 2.0
    comp_bocal = 0.14
    componentes.append({
        "nome": "Entrada água quente (Downspray)",
        "cor": "#E05A47",
        "opacidade": 0.95,
        "triangulos": _triangulos_cilindro_x(
            -(r_ext + comp_bocal), r_int * 0.75, 0.0, z_asp_med, r_bocal
        ),
    })

    # Saída de água fria na bacia (-X)
    z_saida_agua = max(esp + r_bocal + 0.015, zb0 + 0.45 * (zb1 - zb0))
    componentes.append({
        "nome": "Saída água fria (bacia)",
        "cor": "#1B4F9C",
        "opacidade": 0.95,
        "triangulos": _triangulos_cilindro_x(
            -(r_ext + comp_bocal), -r_int, 0.0, z_saida_agua, r_bocal
        ),
    })

    # Ventilador: FD na lateral inferior (+X) ou ID no topo (+Z)
    r_vent = params["diam_vent"] / 2.0
    comp_vent = params["comp_duto_vent"]

    if params["tipo_tiragem"] == "FD":
        z_vent = 0.5 * (zp0 + zp1)
        componentes.append({
            "nome": "Ventilador inferior (Tiragem Forçada - FD)",
            "cor": "#D97706",
            "opacidade": 0.92,
            "triangulos": _triangulos_cilindro_x(r_int, r_ext + comp_vent, 0.0, z_vent, r_vent),
        })
        componentes.append({
            "nome": "Bocal de descarga (topo)",
            "cor": "#64748B",
            "opacidade": 0.45,
            "triangulos": _triangulos_cilindro_z(
                0.0, 0.0, r_ext * 0.92, r_ext * 0.72, h_carc, h_carc + 0.16, fechado=False
            ),
        })
    else:
        h_trans = 0.18
        tris_vent = (
            _triangulos_cilindro_z(0.0, 0.0, r_ext, r_vent, h_carc, h_carc + h_trans, fechado=False)
            + _triangulos_tubo_z(r_vent + esp, r_vent, h_carc + h_trans, h_carc + h_trans + comp_vent)
        )
        componentes.append({
            "nome": "Ventilador superior (Tiragem Induzida - ID)",
            "cor": "#D97706",
            "opacidade": 0.85,
            "triangulos": tris_vent,
        })

    return componentes


# ============================================================
# 3. PRÉVIA INTERATIVA 3D COM PLOTLY (STREAMLIT)
# ============================================================

def criar_figura_plotly_3d(params, opacidade_carcaca=0.25):
    """Cria uma figura 3D interativa (Plotly) com os componentes da torre."""
    import plotly.graph_objects as go

    componentes = construir_componentes_malha(params)
    fig = go.Figure()

    for comp in componentes:
        tris = comp["triangulos"]
        xs, ys, zs = [], [], []
        ii, jj, kk = [], [], []
        for idx, (v0, v1, v2) in enumerate(tris):
            base = 3 * idx
            xs.extend([v0[0], v1[0], v2[0]])
            ys.extend([v0[1], v1[1], v2[1]])
            zs.extend([v0[2], v1[2], v2[2]])
            ii.append(base)
            jj.append(base + 1)
            kk.append(base + 2)

        op = opacidade_carcaca if comp["nome"] == "Carcaça estrutural" else comp["opacidade"]

        fig.add_trace(
            go.Mesh3d(
                x=xs,
                y=ys,
                z=zs,
                i=ii,
                j=jj,
                k=kk,
                color=comp["cor"],
                opacity=op,
                name=comp["nome"],
                showlegend=True,
                flatshading=True,
                lighting=dict(ambient=0.6, diffuse=0.8, roughness=0.5),
            )
        )

    fig.update_layout(
        title=(
            f"Prévia 3D Preliminar — Torre {params['geometria'].capitalize()} "
            f"({params['tipo_tiragem']}) | PH = {params['altura_recheio']:.2f} m"
        ),
        scene=dict(
            xaxis_title="X (m)",
            yaxis_title="Y (m)",
            zaxis_title="Altura Z (m)",
            aspectmode="data",
            camera=dict(eye=dict(x=1.8, y=-1.8, z=1.1)),
        ),
        margin=dict(l=0, r=0, t=45, b=0),
        height=620,
        legend=dict(orientation="v", yanchor="top", y=0.98, xanchor="left", x=0.01),
    )
    return fig


# ============================================================
# 4. EXPORTAÇÃO DIRETA PARA .STL BINÁRIO (EM MILÍMETROS)
# ============================================================

def _normal_triangulo(v0, v1, v2):
    ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
    vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
    nx = uy * vz - uz * vy
    ny = uz * vx - ux * vz
    nz = ux * vy - uy * vx
    norma = math.sqrt(nx * nx + ny * ny + nz * nz)
    if norma == 0.0:
        return (0.0, 0.0, 0.0)
    return (nx / norma, ny / norma, nz / norma)


def gerar_stl_bytes(params, escala_mm=1000.0):
    """
    Gera um arquivo .STL binário em memória (em milímetros, padrão CAD)
    pronto para download no Streamlit ou salvamento em disco.
    """
    componentes = construir_componentes_malha(params)
    todos_triangulos = []
    for comp in componentes:
        todos_triangulos.extend(comp["triangulos"])

    cabecalho = (
        f"Torre Resfriamento MDCT {params['geometria']} {params['tipo_tiragem']}"
    ).encode("ascii", errors="ignore")[:80].ljust(80, b" ")

    partes = [cabecalho, struct.pack("<I", len(todos_triangulos))]

    for v0, v1, v2 in todos_triangulos:
        p0 = (v0[0] * escala_mm, v0[1] * escala_mm, v0[2] * escala_mm)
        p1 = (v1[0] * escala_mm, v1[1] * escala_mm, v1[2] * escala_mm)
        p2 = (v2[0] * escala_mm, v2[1] * escala_mm, v2[2] * escala_mm)
        n = _normal_triangulo(p0, p1, p2)
        partes.append(
            struct.pack(
                "<12fH",
                n[0], n[1], n[2],
                p0[0], p0[1], p0[2],
                p1[0], p1[1], p1[2],
                p2[0], p2[1], p2[2],
                0,
            )
        )

    return b"".join(partes)


# ============================================================
# 5. GERAÇÃO DA MACRO PARAMÉTRICA PARA FREECAD (.FCMacro)
# ============================================================

def gerar_macro_freecad(params):
    """
    Gera o código-fonte de uma macro Python (.FCMacro) para FreeCAD.
    Cria sólidos paramétricos editáveis (em mm) prontos para exportar em .STEP.
    """
    mm = 1000.0
    di = params["dim_interna"] * mm
    de = params["dim_externa"] * mm
    esp = params["espessura_parede"] * mm
    h_carc = params["h_carcaca"] * mm
    zb0, zb1 = params["z_bacia"][0] * mm, params["z_bacia"][1] * mm
    zp0, zp1 = params["z_plenum_inf"][0] * mm, params["z_plenum_inf"][1] * mm
    zr0, zr1 = params["z_recheio"][0] * mm, params["z_recheio"][1] * mm
    za0, za1 = params["z_aspersao"][0] * mm, params["z_aspersao"][1] * mm
    ze0, ze1 = params["z_eliminador"][0] * mm, params["z_eliminador"][1] * mm
    diam_vent = params["diam_vent"] * mm
    comp_vent = params["comp_duto_vent"] * mm
    diam_bocal = params["diam_bocal_agua"] * mm

    return f"""# -*- coding: utf-8 -*-
# Macro gerada pelo Simulador de Torre de Resfriamento (MDCT)
# Geometria: {params['geometria']} | Tiragem: {params['tipo_tiragem']} | Recheio: {params['codigo_recheio']}
# Carga térmica: {params['carga_termica_kw']:.2f} kW | Vazão de ar: {params['vazao_ar_m3min']:.2f} m3/min
# Unidades no FreeCAD: milímetros (mm)

import FreeCAD as App
import Part

doc = App.newDocument("Torre_Resfriamento_MDCT")

# ============================================================
# PARÂMETROS CONSTRUTIVOS (EDITE AQUI SE DESEJAR REGERAR)
# ============================================================
GEOMETRIA = "{params['geometria']}"
TIPO_TIRAGEM = "{params['tipo_tiragem']}"

DIM_INTERNA = {di:.2f}      # lado interno ou diâmetro interno (mm)
ESPESSURA = {esp:.2f}       # espessura da parede (mm)
DIM_EXTERNA = {de:.2f}      # dimensão externa (mm)
H_CARCACA = {h_carc:.2f}    # altura da carcaça (mm)

Z_BACIA = ({zb0:.2f}, {zb1:.2f})
Z_PLENUM_INF = ({zp0:.2f}, {zp1:.2f})
Z_RECHEIO = ({zr0:.2f}, {zr1:.2f})
Z_ASPERSAO = ({za0:.2f}, {za1:.2f})
Z_ELIMINADOR = ({ze0:.2f}, {ze1:.2f})

DIAM_VENT = {diam_vent:.2f}
COMP_VENT = {comp_vent:.2f}
DIAM_BOCAL = {diam_bocal:.2f}
COMP_BOCAL = 140.0


def adicionar_peca(nome, forma, cor=(0.7, 0.7, 0.7), transparencia=0):
    obj = doc.addObject("Part::Feature", nome)
    obj.Shape = forma
    if App.GuiUp:
        obj.ViewObject.ShapeColor = cor
        obj.ViewObject.Transparency = transparencia
    return obj


r_ext = DIM_EXTERNA / 2.0
r_int = DIM_INTERNA / 2.0
pecas = []

# 1. Carcaça externa oca + internos principais
if GEOMETRIA == "quadrada":
    bloco_ext = Part.makeBox(DIM_EXTERNA, DIM_EXTERNA, H_CARCACA, App.Vector(-r_ext, -r_ext, 0))
    corte_int = Part.makeBox(DIM_INTERNA, DIM_INTERNA, H_CARCACA, App.Vector(-r_int, -r_int, ESPESSURA))
    carcaca = bloco_ext.cut(corte_int)

    bacia_agua = Part.makeBox(
        DIM_INTERNA - 4.0, DIM_INTERNA - 4.0, Z_BACIA[1] - ESPESSURA,
        App.Vector(-(r_int - 2.0), -(r_int - 2.0), ESPESSURA),
    )
    recheio = Part.makeBox(
        DIM_INTERNA - 4.0, DIM_INTERNA - 4.0, Z_RECHEIO[1] - Z_RECHEIO[0],
        App.Vector(-(r_int - 2.0), -(r_int - 2.0), Z_RECHEIO[0]),
    )
    eliminador = Part.makeBox(
        DIM_INTERNA - 4.0, DIM_INTERNA - 4.0, Z_ELIMINADOR[1] - Z_ELIMINADOR[0],
        App.Vector(-(r_int - 2.0), -(r_int - 2.0), Z_ELIMINADOR[0]),
    )
else:
    cil_ext = Part.makeCylinder(r_ext, H_CARCACA, App.Vector(0, 0, 0))
    cil_int = Part.makeCylinder(r_int, H_CARCACA, App.Vector(0, 0, ESPESSURA))
    carcaca = cil_ext.cut(cil_int)

    bacia_agua = Part.makeCylinder(r_int - 2.0, Z_BACIA[1] - ESPESSURA, App.Vector(0, 0, ESPESSURA))
    recheio = Part.makeCylinder(r_int - 2.0, Z_RECHEIO[1] - Z_RECHEIO[0], App.Vector(0, 0, Z_RECHEIO[0]))
    eliminador = Part.makeCylinder(r_int - 2.0, Z_ELIMINADOR[1] - Z_ELIMINADOR[0], App.Vector(0, 0, Z_ELIMINADOR[0]))

# 2. Abertura e duto do ventilador
if TIPO_TIRAGEM == "FD":
    z_vent = 0.5 * (Z_PLENUM_INF[0] + Z_PLENUM_INF[1])
    furo_vent = Part.makeCylinder(
        DIAM_VENT / 2.0, r_ext + 40.0, App.Vector(0, 0, z_vent), App.Vector(1, 0, 0)
    )
    carcaca = carcaca.cut(furo_vent)

    duto_ext = Part.makeCylinder(
        DIAM_VENT / 2.0 + ESPESSURA, COMP_VENT, App.Vector(r_int, 0, z_vent), App.Vector(1, 0, 0)
    )
    duto_int = Part.makeCylinder(
        DIAM_VENT / 2.0, COMP_VENT + 10.0, App.Vector(r_int - 5.0, 0, z_vent), App.Vector(1, 0, 0)
    )
    ventilador = duto_ext.cut(duto_int)

    cone_ext = Part.makeCone(r_ext * 0.92, r_ext * 0.72, 160.0, App.Vector(0, 0, H_CARCACA))
    cone_int = Part.makeCone(r_ext * 0.92 - ESPESSURA, r_ext * 0.72 - ESPESSURA, 160.0, App.Vector(0, 0, H_CARCACA))
    pecas.append(adicionar_peca("Bocal_Descarga", cone_ext.cut(cone_int), (0.45, 0.52, 0.60), 40))
else:
    h_trans = 180.0
    cone_ext = Part.makeCone(r_ext, DIAM_VENT / 2.0 + ESPESSURA, h_trans, App.Vector(0, 0, H_CARCACA))
    cone_int = Part.makeCone(r_int, DIAM_VENT / 2.0, h_trans, App.Vector(0, 0, H_CARCACA))
    chamine_ext = Part.makeCylinder(DIAM_VENT / 2.0 + ESPESSURA, COMP_VENT, App.Vector(0, 0, H_CARCACA + h_trans))
    chamine_int = Part.makeCylinder(DIAM_VENT / 2.0, COMP_VENT + 10.0, App.Vector(0, 0, H_CARCACA + h_trans - 5.0))
    ventilador = cone_ext.cut(cone_int).fuse(chamine_ext.cut(chamine_int))

# 3. Bocais de água (entrada quente - downspray | saída fria - bacia)
z_asp = 0.5 * (Z_ASPERSAO[0] + Z_ASPERSAO[1])
bocal_quente = Part.makeCylinder(
    DIAM_BOCAL / 2.0, COMP_BOCAL + r_ext + r_int * 0.75,
    App.Vector(-(r_ext + COMP_BOCAL), 0, z_asp), App.Vector(1, 0, 0),
)

z_saida = max(ESPESSURA + DIAM_BOCAL / 2.0 + 15.0, Z_BACIA[0] + 0.45 * (Z_BACIA[1] - Z_BACIA[0]))
bocal_frio = Part.makeCylinder(
    DIAM_BOCAL / 2.0, COMP_BOCAL + ESPESSURA + 10.0,
    App.Vector(-(r_ext + COMP_BOCAL), 0, z_saida), App.Vector(1, 0, 0),
)

pecas.append(adicionar_peca("Carcaca_Torre", carcaca, (0.55, 0.62, 0.68), 65))
pecas.append(adicionar_peca("Bacia_Agua_Fria", bacia_agua, (0.17, 0.49, 0.91), 25))
pecas.append(adicionar_peca("Recheio_Empacotado", recheio, (0.18, 0.62, 0.41), 15))
pecas.append(adicionar_peca("Eliminador_Gotas", eliminador, (0.09, 0.64, 0.72), 20))
pecas.append(adicionar_peca("Conjunto_Ventilador", ventilador, (0.85, 0.47, 0.02), 10))
pecas.append(adicionar_peca("Bocal_Agua_Quente", bocal_quente, (0.88, 0.35, 0.28), 0))
pecas.append(adicionar_peca("Bocal_Agua_Fria", bocal_frio, (0.11, 0.31, 0.61), 0))

doc.recompute()

if App.GuiUp:
    import FreeCADGui as Gui
    Gui.ActiveDocument.ActiveView.viewIsometric()
    Gui.SendMsgToActiveView("ViewFit")

# Para exportar .STEP automaticamente ao rodar a macro, descomente e ajuste o caminho:
# Part.export(pecas, "Torre_Resfriamento_MDCT.step")
"""
