"""
Lume Arquitetura - Construtor 3D (modo criativo)
Trabalho de Computação Gráfica

Requisitos:   pip install pyvista numpy        (o modo_construcao.py precisa estar na mesma pasta)

Linha de comando:  --construir  abre já no modo construção | --casa  abre com a Casa Modelo
                   --tour  inicia o tour automático | --seguro  sem texturas e sem sombras

DOIS MODOS  (tecla B, ou o botão no canto superior direito)
  VISUALIZAÇÃO ...... só olhar: nada pode ser alterado, a tela fica limpa (é como abre)
  CONSTRUÇÃO ........ aparece a grade no terreno, a barra de itens e o controle de andar

ANDARES (modo construção, como no The Sims)
  PgUp / PgDn (ou setas Cima / Baixo, ou os botões na tela) sobem e descem o andar.
  No térreo, o que está nos andares de cima some; no 2º andar, o térreo aparece embaixo.
  [  ]  ajuste fino da altura dentro do andar (ex.: 0,95 m para pôr algo sobre uma bancada)

CÂMERA LIVRE (modo fantasma)
  W A S D ............ mover       Espaço ........ subir   |   Ctrl ... descer (R e F também)
  Shift .............. mais rápido  Scroll ........ avançar / recuar
  Botão direito + mouse olhar em volta
  Tab ................ câmera ÓRBITA (gira em volta da casa; scroll = zoom)

MENU  (engrenagem no canto superior direito, ou Esc com tudo fechado)
  Ambiente: sombras, horário, sol, portas | Câmera e corte: câmera, corte, vistas, tour, fotos
  Projeto: modo, resumo e custo, salvar/carregar, terreno vazio, casa modelo | Comandos: lista completa

CONSTRUIR
  1 a 9 .............. escolhe o item da barra de baixo
  E .................. abre/fecha o INVENTÁRIO (cada item tem um desenho e o nome)
  Clique/arraste ..... usa o item: antes de colocar aparece o "fantasma" (verde = pode, vermelho = não)
  G .................. gira o item a colocar, o móvel selecionado ou a direção do telhado
  Esc ................ volta para a Mão       Z ... desfaz       Y ... mostra/esconde telhados

  Mão ................ clique seleciona, arrastar move móveis, Delete apaga
  Demolir ............ clique ou arraste sobre as peças para apagar

INVENTÁRIO - "Ver por": Categoria | Cômodo | Função
  Cômodo: Cozinha, Banheiro, Quarto, Sala.  Função: Conforto, Superfícies, Hidráulica, Eletro,
  Iluminação, Decoração. Os móveis mostram o preço; o menu (Projeto) soma o custo.
PALETA (coluna da esquerda, aparece com Cômodo, Parede, Muro, Piso, Telhado e as ferramentas de pintura)
  Clique numa textura e numa cor: o que você construir a seguir já sai assim.
  Aba "Pintura": Pintar paredes / Trocar piso / Trocar telhado = clique ou arraste para repintar.

CORTE   C alterna (eixo X / Y / Z / sem corte)   ,  .  move o corte
APRESENTAÇÃO   F1..F5 vistas prontas | P tour | F12 salva as imagens do relatório
AMBIENTE   N hora | T sol anda | H sombras | O abre/fecha portas
ARQUIVOS   F5 salvar | F9 carregar | F6 terreno vazio | F7 casa modelo | K lista de comandos
"""
import faulthandler
import json
import math
import os
import sys
import time
import traceback

# --- Diagnóstico: se algo der errado, o motivo aparece no console E fica salvo em erro_lume.txt
if getattr(sys, "frozen", False):                  # rodando como .exe (PyInstaller)
    PASTA = os.path.dirname(sys.executable)
else:
    PASTA = os.path.dirname(os.path.abspath(globals().get("__file__", ".")))
LOG_ERRO = os.path.join(PASTA, "erro_lume.txt")
SEGURO = "--seguro" in sys.argv        # python visualizador_lume.py --seguro
try:
    _log = open(LOG_ERRO, "w", encoding="utf-8")
    faulthandler.enable(file=_log)      # também registra falhas "nativas" (a janela some sem erro)
except Exception:
    _log = None


def etapa(msg):
    """Mostra em que passo o programa está (e grava no log)."""
    print(f"[Lume] {msg}", flush=True)
    if _log is not None:
        try:
            _log.write(f"[etapa] {msg}\n")
            _log.flush()
        except Exception:
            pass


def pausar(msg="Pressione Enter para fechar..."):
    try:
        input("\n" + msg)
    except Exception:
        pass


def _erro_fatal(tipo, valor, tb):
    texto = "".join(traceback.format_exception(tipo, valor, tb))
    print("\n" + "=" * 70 + "\nOCORREU UM ERRO:\n" + texto + "=" * 70, flush=True)
    try:
        with open(LOG_ERRO, "a", encoding="utf-8") as f:
            f.write("\n" + texto)
        print(f"(o erro também foi salvo em {LOG_ERRO})", flush=True)
    except Exception:
        pass
    pausar()


sys.excepthook = _erro_fatal
etapa("Importando bibliotecas...")

import numpy as np
import pyvista as pv
from vtkmodules.vtkRenderingCore import vtkTextActor

etapa(f"Python {sys.version.split()[0]} | PyVista {pv.__version__}")
if PASTA not in sys.path:
    sys.path.insert(0, PASTA)
try:
    import modo_construcao as mc
    etapa(f"Catálogo e paletas carregados ({len(mc.Catalog())} itens à venda).")
except Exception as _e:                       # sem o arquivo, o programa roda com o inventário simples
    mc = None
    etapa(f"AVISO: modo_construcao.py não foi encontrado/carregado ({_e}). "
          "Sem ele não há filtro por cômodo/função nem paleta de cores.")

# --------------------------------------------------------------------------
# Opções
# --------------------------------------------------------------------------
TEXTURAS = True                  # False = cores lisas (mais leve)
SOMBRAS_PADRAO = True            # False = começa sem sombras (a tecla H liga/desliga)
INICIAR_COM_CASA_MODELO = "--casa" in sys.argv   # --casa: já abre com a casa de exemplo (ou mude para True)
if SEGURO:                       # modo seguro: sem texturas e sem sombras
    TEXTURAS = False
    SOMBRAS_PADRAO = False

# --------------------------------------------------------------------------
# Medidas (metros)
# --------------------------------------------------------------------------
ESP = 0.2                 # espessura das paredes
LAJE = 0.2                # espessura de pisos e lajes
ALT_PAREDE = 3.0          # altura das paredes
ALT_ANDAR = ALT_PAREDE + LAJE
TELHADO_K = 0.55          # tangente da inclinação do telhado (~28,8 graus)
NIVEL_MAX = 4             # andares acima do térreo
GRID = 0.25               # "encaixe" dos móveis
LAYOUT_FILE = os.path.join(PASTA, "layout_casa.json")
CENTRO = np.array([5.0, 4.0, 3.2])      # centro do terreno (corte, órbita, sol)
LOTE = (-7.0, 17.0, -6.0, 14.0)         # x0, x1, y0, y1 da grade de construção

# --------------------------------------------------------------------------
# Materiais
# --------------------------------------------------------------------------
STYLE = {
    "parede":   dict(color="#f3efe6"),
    "concreto": dict(color="#b8b5ad"),
    "piso":     dict(color="#c9a77d"),
    "ceramica": dict(color="#cfd8dc"),
    "calcada":  dict(color="#bdb8ad"),
    "agua":     dict(color="#3f8fd8", opacity=0.85, specular=0.8, specular_power=40),
    "vidro":    dict(color="#9fd3f2", opacity=0.35, specular=1.0, specular_power=60),
    "madeira":  dict(color="#8b5a3c"),
    "porta":    dict(color="#7a4b2e"),
    "telhado":  dict(color="#b4533c"),
    "tijolo_x": dict(color="#a8503c"),     # tijolo em paredes que correm ao longo de x
    "tijolo_y": dict(color="#a8503c"),     # tijolo em paredes que correm ao longo de y
    "azulejo_x": dict(color="#f2f5f6", specular=0.4, specular_power=30),
    "azulejo_y": dict(color="#f2f5f6", specular=0.4, specular_power=30),
    "papel_x":  dict(color="#dad3ec"),
    "papel_y":  dict(color="#dad3ec"),
    "carpete":  dict(color="#8c8e92"),
    "cimento":  dict(color="#8e8c88"),
    "ardosia":  dict(color="#3d4044"),
    "metal":    dict(color="#4a4f54", specular=0.6, specular_power=40),
    "terracota": dict(color="#b4533c"),
    "lampada":  dict(color="#e9e4d6"),
    "sofa":     dict(color="#4a6c8f"),
    "moveis":   dict(color="#d2ad84"),
    "cama":     dict(color="#e9e2d4"),
    "branco":   dict(color="#f7f7f5"),
    "preto":    dict(color="#2a2d32"),
    "verde":    dict(color="#4f8f4a"),
    "tapete":   dict(color="#7da3c4"),
    "granito":  dict(color="#4b4f55"),
}
PISO_MAT = {"madeira": "piso", "ceramica": "ceramica", "concreto": "concreto",
            "calcada": "calcada", "agua": "agua"}

# --------------------------------------------------------------------------
# Estado do programa
# --------------------------------------------------------------------------
state = dict(
    rodando=True,
    hotbar=["mao", "demolir", "comodo", "parede_b", "janela", "porta",
            "piso", "telhado2", "sofa"],
    slot=0, inv=False, help=True,
    visao="cat",                                   # como o inventário está organizado: cat | room | func
    vis={"cat": "Estrutura", "room": "kitchen", "func": "comfort"},   # aba escolhida em cada visão
    estilo={"walls": ("matte_paint", "white"), "floors": ("wood_planks", "oak"),
            "roofs": ("ceramic_tile", "terracotta")},                  # paleta atual: (textura, cor)
    pintando=None, menu=False, menu_aba="ambiente", msg_visto="", msg_ate=0.0, dica_ate=0.0,
    modo="visualizar", nivel=0, mostrar_telhado=True,      # modo construir/visualizar e andar atual
    render_pedido=False, previa_suja=False, previa_t=0.0, key_t={},
    z=0.0, rot=0, eixo_telhado="auto",
    selected=None, alvo=None, alvo_cor=None,
    keys=set(), mouse=None, ldown=None, rdown=False, ui_click=False,
    ancora=None, grab=None, dragging=False, drag_item=None, drag_pos=None, demolindo=None,
    previa_key=None, msg="",
    hora=15.0, ciclo=False, noite=0.0, sombras=False, portas=False,
    voo=None, hud_t=0.0, modelo=False, sujo=set(), janela_pronta=False,
)


def mix(a, b, t):
    """Mistura duas cores ('#rrggbb' ou tupla 0-1); devolve uma tupla 0-1."""
    def rgb(c):
        if isinstance(c, str):
            c = c.lstrip("#")
            return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], float) / 255.0
        return np.asarray(c, float)
    t = float(np.clip(t, 0.0, 1.0))
    return tuple(rgb(a) * (1 - t) + rgb(b) * t)


def arr(v):
    """Arredonda para o inteiro mais próximo (0,5 sobe)."""
    return int(math.floor(v + 0.5))


# --------------------------------------------------------------------------
# Texturas procedurais (geradas por código, sem arquivos de imagem)
# --------------------------------------------------------------------------
def _ruido(n, c, rng):
    """Ruído suave que se repete sem emendas (c células por lado)."""
    base = np.pad(rng.random((c, c)), ((0, 1), (0, 1)), mode="wrap")
    xs = np.linspace(0, c, n, endpoint=False)
    i = xs.astype(int)
    f = xs - i
    fx, fy = f[:, None], f[None, :]
    a, b = base[np.ix_(i, i)], base[np.ix_(i + 1, i)]
    c_, d = base[np.ix_(i, i + 1)], base[np.ix_(i + 1, i + 1)]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c_ * (1 - fx) * fy + d * fx * fy


def _tex_tijolo(base=(172, 82, 60)):
    """Ladrilho de 0,6 m: 8 fileiras de 3 tijolos (a cor do tijolo é o parâmetro; a junta é cinza claro)."""
    rng = np.random.default_rng(1)
    n, linhas, tij = 480, 8, 3
    h, w = n // linhas, n // tij
    Y, X = np.mgrid[0:n, 0:n]
    row = Y // h
    xs = (X + (row % 2) * (w // 2)) % n
    col = xs // w
    tom = rng.uniform(0.78, 1.1, (linhas, tij))[row, col][..., None]
    img = np.array(base, float) * tom
    img += (_ruido(n, 32, rng)[..., None] - 0.5) * 34
    img += (rng.random((n, n, 1)) - 0.5) * 14
    junta = ((Y % h) < 5) | ((xs % w) < 5)
    img[junta] = np.array([204.0, 199.0, 188.0]) + (rng.random((int(junta.sum()), 1)) - 0.5) * 12
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_madeira(base=(198, 150, 100)):
    """Ladrilho de 1 m: 8 tábuas de piso com emendas."""
    rng = np.random.default_rng(2)
    n, tab = 512, 8
    h = n // tab
    Y, X = np.mgrid[0:n, 0:n]
    pl = Y // h
    emenda = rng.integers(60, n - 60, tab)
    seg = (X > emenda[pl]).astype(int)
    tom = rng.uniform(0.82, 1.15, (tab, 2))[pl, seg][..., None]
    veio = 0.07 * np.sin(Y * 0.55 + 14 * _ruido(n, 8, rng)) + 0.04 * (_ruido(n, 64, rng) - 0.5)
    img = np.array(base, float) * tom * (1 + veio[..., None])
    img += (rng.random((n, n, 1)) - 0.5) * 10
    fresta = ((Y % h) < 2) | (np.abs(X - emenda[pl]) < 2)
    img[fresta] = np.array(base, float) * 0.46
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_ceramica(base=(208, 218, 222)):
    """Ladrilho de 1 m: placas de 25 cm com rejunte (porcelanato)."""
    rng = np.random.default_rng(5)
    n = 512
    Y, X = np.mgrid[0:n, 0:n]
    cel = (Y // 128) * 4 + (X // 128)
    tom = rng.uniform(0.94, 1.04, 16)[cel][..., None]
    img = np.array(base, float) * tom
    img += (_ruido(n, 16, rng)[..., None] - 0.5) * 10
    rejunte = ((Y % 128) < 3) | ((X % 128) < 3)
    img[rejunte] = np.array(base, float) * 0.72
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_azulejo(base=(242, 245, 246)):
    """Ladrilho de 0,6 m: azulejos de 15 cm com rejunte claro."""
    rng = np.random.default_rng(6)
    n = 480
    Y, X = np.mgrid[0:n, 0:n]
    cel = (Y // 120) * 4 + (X // 120)
    tom = rng.uniform(0.96, 1.03, 16)[cel][..., None]
    img = np.array(base, float) * tom
    img += (_ruido(n, 24, rng)[..., None] - 0.5) * 6
    rejunte = ((Y % 120) < 3) | ((X % 120) < 3)
    img[rejunte] = np.array([212.0, 212.0, 206.0])
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_papel(base=(218, 211, 236)):
    """Ladrilho de 0,6 m: papel de parede listrado."""
    rng = np.random.default_rng(7)
    n = 480
    Y, X = np.mgrid[0:n, 0:n]
    faixa = (X // 40) % 2
    tom = np.where(faixa == 0, 1.0, 0.9)[..., None]
    img = np.array(base, float) * tom
    img[(X % 40) < 2] *= 1.08
    img += (_ruido(n, 40, rng)[..., None] - 0.5) * 10 + (rng.random((n, n, 1)) - 0.5) * 6
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_carpete(base=(140, 142, 146)):
    """Ladrilho de 0,5 m: carpete com fibras."""
    rng = np.random.default_rng(8)
    n = 256
    tom = 0.82 + 0.22 * rng.random((n, n)) + 0.12 * _ruido(n, 32, rng)
    return np.clip(np.array(base, float) * tom[..., None], 0, 255).astype(np.uint8)


def _tex_cimento(base=(142, 140, 136)):
    """Ladrilho de 2 m: cimento queimado, manchado."""
    rng = np.random.default_rng(9)
    n = 512
    tom = 0.82 + 0.35 * _ruido(n, 6, rng) + 0.18 * _ruido(n, 32, rng) + 0.06 * rng.random((n, n))
    return np.clip(np.array(base, float) * (tom - 0.1)[..., None], 0, 255).astype(np.uint8)


def _tex_telhado(base=(178, 86, 60)):
    """Ladrilho de 1 m: 8 fileiras de telhas de barro."""
    rng = np.random.default_rng(3)
    n, linhas, tel = 512, 8, 4
    h, w = n // linhas, n // tel
    Y, X = np.mgrid[0:n, 0:n]
    row = Y // h
    xs = (X + (row % 2) * (w // 2)) % n
    col = xs // w
    yl = (Y % h) / h
    xl = (xs % w) / w
    tom = rng.uniform(0.82, 1.12, (linhas, tel))[row, col]
    luz = (0.72 + 0.4 * (1 - yl)) * (0.9 + 0.1 * np.sin(xl * np.pi))
    img = np.array(base, float) * (tom * luz)[..., None]
    img += (_ruido(n, 40, rng)[..., None] - 0.5) * 24
    borda = ((xs % w) < 3) | ((Y % h) > h - 5)
    img[borda] *= 0.55
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_ardosia(base=(61, 64, 68)):
    """Ladrilho de 0,8 m: lajes irregulares de ardósia."""
    rng = np.random.default_rng(10)
    n, linhas = 512, 4
    h = n // linhas
    Y, X = np.mgrid[0:n, 0:n]
    row = Y // h
    desloc = rng.integers(0, n, linhas)
    xs = (X + desloc[row]) % n
    larg = 128 + 64 * (row % 2)
    col = xs // larg
    tom = rng.uniform(0.85, 1.18, (linhas, 8))[row, col][..., None]
    img = np.array(base, float) * tom + (_ruido(n, 24, rng)[..., None] - 0.5) * 22
    fresta = ((Y % h) < 3) | ((xs % larg) < 3)
    img[fresta] = np.array(base, float) * 0.45
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_metal(base=(74, 79, 84)):
    """Ladrilho de 1 m: painéis metálicos com nervuras."""
    rng = np.random.default_rng(11)
    n = 512
    Y, X = np.mgrid[0:n, 0:n]
    xp = X % 256
    brilho = 0.9 + 0.2 * np.abs(np.sin(xp / 256 * np.pi))
    img = np.array(base, float) * brilho[..., None] + (rng.random((n, n, 1)) - 0.5) * 6
    img[xp < 6] *= 0.6
    img[(xp >= 6) & (xp < 10)] *= 1.25
    return np.clip(img, 0, 255).astype(np.uint8)


def _tex_grama():
    """Ladrilho de 3 m de gramado."""
    rng = np.random.default_rng(4)
    n = 512
    tom = 0.72 + 0.35 * _ruido(n, 8, rng) + 0.25 * _ruido(n, 64, rng) + 0.12 * rng.random((n, n))
    img = np.array([84.0, 142.0, 64.0]) * tom[..., None]
    return np.clip(img, 0, 255).astype(np.uint8)


def _nova_textura(img):
    t = pv.Texture(img)
    try:
        t.repeat = True
        t.interpolate = True
        t.mipmap = True
    except Exception:
        pass
    return t


GRAMA = None
if TEXTURAS:
    try:
        GRAMA = _nova_textura(_tex_grama())
    except Exception:
        GRAMA = None

# textura -> (função geradora, cor padrão RGB)
GERADORES = {
    "tijolo": (_tex_tijolo, (172, 82, 60)), "madeira": (_tex_madeira, (198, 150, 100)),
    "ceramica": (_tex_ceramica, (208, 218, 222)), "telhado": (_tex_telhado, (178, 86, 60)),
    "azulejo": (_tex_azulejo, (242, 245, 246)), "papel": (_tex_papel, (218, 211, 236)),
    "carpete": (_tex_carpete, (140, 142, 146)), "cimento": (_tex_cimento, (142, 140, 136)),
    "ardosia": (_tex_ardosia, (61, 64, 68)), "metal": (_tex_metal, (74, 79, 84)),
}
# material (base) -> (textura, plano de projeção, tamanho do ladrilho em metros)
MAPA = {
    "piso": ("madeira", "xy", 1.0), "ceramica": ("ceramica", "xy", 1.0),
    "carpete": ("carpete", "xy", 0.5), "cimento": ("cimento", "xy", 2.0),
    "telhado": ("telhado", "xy", 1.0), "ardosia": ("ardosia", "xy", 0.8), "metal": ("metal", "xy", 1.0),
    "tijolo_x": ("tijolo", "xz", 0.6), "tijolo_y": ("tijolo", "yz", 0.6),
    "azulejo_x": ("azulejo", "xz", 0.6), "azulejo_y": ("azulejo", "yz", 0.6),
    "papel_x": ("papel", "xz", 0.6), "papel_y": ("papel", "yz", 0.6),
}
_tex_cache: dict = {}


def textura_para(base, cor_hex):
    """Textura do material `base` na cor `cor_hex` ('#rrggbb' ou None = cor padrão). Gera sob demanda."""
    tex_id = MAPA[base][0]
    chave = (tex_id, cor_hex)
    if chave not in _tex_cache:
        fn, padrao = GERADORES[tex_id]
        rgb = padrao if not cor_hex else tuple(int(cor_hex[i:i + 2], 16) for i in (1, 3, 5))
        try:
            _tex_cache[chave] = _nova_textura(fn(rgb))
        except Exception:
            _tex_cache[chave] = None
    return _tex_cache[chave]


def mapear(malha, plano, s):
    """Gera coordenadas de textura projetando a malha em um plano (repetindo o ladrilho)."""
    u, v = {"xy": ((s, 0, 0), (0, s, 0)),
            "xz": ((s, 0, 0), (0, 0, s)),
            "yz": ((0, s, 0), (0, 0, s))}[plano]
    return malha.texture_map_to_plane(origin=(0, 0, 0), point_u=u, point_v=v)


# --------------------------------------------------------------------------
# Geometria básica
# --------------------------------------------------------------------------
def solid(mesh):
    """Deixa a malha triangulada, sem pontos duplicados e com orientação consistente."""
    mesh = mesh.triangulate().clean()
    return mesh.compute_normals(
        cell_normals=True, point_normals=False,
        auto_orient_normals=True, consistent_normals=True,
    )


_box_cache = {}


def box(x0, x1, y0, y1, z0, z1):
    """Caixa fechada. O molde de cada tamanho é criado uma vez e depois só deslocado."""
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    k = (round(sx, 4), round(sy, 4), round(sz, 4))
    base = _box_cache.get(k)
    if base is None:
        base = solid(pv.Box(bounds=(0, sx, 0, sy, 0, sz)))
        _box_cache[k] = base
    return base.translate((x0, y0, z0), inplace=False)


def prisma(eixo, c0, c1, poly):
    """Prisma extrudado de c0 a c1 ao longo de 'eixo' a partir de um polígono convexo (p, z)."""
    n = len(poly)
    if eixo == "x":
        pts = [(c0, p, z) for p, z in poly] + [(c1, p, z) for p, z in poly]
    else:
        pts = [(p, c0, z) for p, z in poly] + [(p, c1, z) for p, z in poly]
    faces = [n, *range(n), n, *range(n, 2 * n)]
    for i in range(n):
        j = (i + 1) % n
        faces += [4, i, j, j + n, i + n]
    return solid(pv.PolyData(np.array(pts, float), faces))


def rot_bounds(b, k):
    """Gira as caixas locais k * 90 graus em torno do eixo z."""
    x0, x1, y0, y1, z0, z1 = b
    for _ in range(k % 4):
        x0, x1, y0, y1 = -y1, -y0, x0, x1
    return (x0, x1, y0, y1, z0, z1)


def overlap3(a, b):
    """As duas caixas (x0,x1,y0,y1,z0,z1) se sobrepõem?"""
    return (a[0] < b[1] - 1e-6 and b[0] < a[1] - 1e-6 and
            a[2] < b[3] - 1e-6 and b[2] < a[3] - 1e-6 and
            a[4] < b[5] - 1e-6 and b[4] < a[5] - 1e-6)


# --------------------------------------------------------------------------
# Catálogo de móveis e objetos
#   Cada objeto é um conjunto de caixas (material, (x0,x1,y0,y1,z0,z1)) em
#   coordenadas locais: origem no centro da base, "frente" do objeto = +y.
#   size = (largura, profundidade) da área ocupada no chão.
# --------------------------------------------------------------------------
def _cadeira():
    p = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 0.18, sy * 0.18
            p.append(("moveis", (cx - 0.02, cx + 0.02, cy - 0.02, cy + 0.02, 0.0, 0.43)))
    p.append(("moveis", (-0.22, 0.22, -0.22, 0.22, 0.43, 0.48)))
    p.append(("moveis", (-0.22, 0.22, -0.22, -0.17, 0.48, 0.95)))
    return p


def _mesa_jantar():
    p = [("moveis", (-0.8, 0.8, -0.45, 0.45, 0.72, 0.77))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = sx * 0.72, sy * 0.37
            p.append(("moveis", (cx - 0.04, cx + 0.04, cy - 0.04, cy + 0.04, 0.0, 0.72)))
    return p


def _escada():
    """15 degraus de 0,20 m (+ o piso do andar de cima = 16 espelhos = 3,20 m)."""
    n, comp = 15, 4.0 / 15
    return [("madeira", (-0.5, 0.5, -2.0 + comp * (i - 1), -2.0 + comp * i, 0.0, 0.2 * i))
            for i in range(1, n + 1)]


CATALOG = {
    "sofa": dict(nome="Sofá", curto="Sofá", cat="Móveis", size=(2.0, 0.9), parts=[
        ("sofa", (-1.0, 1.0, -0.45, 0.45, 0.0, 0.42)),
        ("sofa", (-1.0, 1.0, -0.45, -0.2, 0.42, 0.9)),
        ("sofa", (-1.0, -0.8, -0.2, 0.45, 0.42, 0.62)),
        ("sofa", (0.8, 1.0, -0.2, 0.45, 0.42, 0.62)),
    ]),
    "mesa_centro": dict(nome="Mesa de centro", curto="M.centro", cat="Móveis", size=(1.0, 0.6), parts=[
        ("moveis", (-0.5, 0.5, -0.3, 0.3, 0.38, 0.43)),
        ("moveis", (-0.45, -0.38, -0.25, 0.25, 0.0, 0.38)),
        ("moveis", (0.38, 0.45, -0.25, 0.25, 0.0, 0.38)),
    ]),
    "mesa_jantar": dict(nome="Mesa de jantar", curto="Mesa", cat="Móveis", size=(1.6, 0.9),
                        parts=_mesa_jantar()),
    "cadeira": dict(nome="Cadeira", curto="Cadeira", cat="Móveis", size=(0.45, 0.45),
                    parts=_cadeira()),
    "cama_casal": dict(nome="Cama de casal", curto="C.casal", cat="Móveis", size=(1.7, 2.2), parts=[
        ("cama", (-0.8, 0.8, -1.05, 1.05, 0.0, 0.45)),
        ("moveis", (-0.85, 0.85, -1.1, -1.0, 0.0, 1.1)),
        ("branco", (-0.7, -0.1, -0.95, -0.55, 0.45, 0.55)),
        ("branco", (0.1, 0.7, -0.95, -0.55, 0.45, 0.55)),
    ]),
    "cama_solteiro": dict(nome="Cama de solteiro", curto="C.solt.", cat="Móveis", size=(1.0, 2.2), parts=[
        ("cama", (-0.45, 0.45, -1.05, 1.05, 0.0, 0.45)),
        ("moveis", (-0.5, 0.5, -1.1, -1.0, 0.0, 1.0)),
        ("branco", (-0.3, 0.3, -0.95, -0.55, 0.45, 0.55)),
    ]),
    "criado": dict(nome="Criado-mudo", curto="Criado", cat="Móveis", size=(0.45, 0.4), parts=[
        ("moveis", (-0.225, 0.225, -0.2, 0.2, 0.0, 0.5)),
    ]),
    "guarda_roupa": dict(nome="Guarda-roupa", curto="Armário", cat="Móveis", size=(1.8, 0.6), parts=[
        ("moveis", (-0.9, 0.9, -0.3, 0.3, 0.0, 2.1)),
        ("preto", (-0.05, -0.03, 0.30, 0.32, 0.9, 1.3)),
        ("preto", (0.03, 0.05, 0.30, 0.32, 0.9, 1.3)),
    ]),
    "estante": dict(nome="Estante", curto="Estante", cat="Móveis", size=(1.0, 0.35), parts=[
        ("moveis", (-0.5, 0.5, -0.175, 0.175, 0.0, 1.8)),
        ("cama", (-0.45, 0.45, -0.1, 0.175, 0.3, 0.34)),
        ("cama", (-0.45, 0.45, -0.1, 0.175, 0.9, 0.94)),
        ("cama", (-0.45, 0.45, -0.1, 0.175, 1.5, 1.54)),
    ]),
    "escrivaninha": dict(nome="Escrivaninha com monitor", curto="Escriv.", cat="Móveis",
                         size=(1.3, 0.65), parts=[
        ("moveis", (-0.65, 0.65, -0.325, 0.325, 0.72, 0.76)),
        ("moveis", (-0.63, -0.58, -0.3, 0.3, 0.0, 0.72)),
        ("moveis", (0.58, 0.63, -0.3, 0.3, 0.0, 0.72)),
        ("preto", (-0.3, 0.3, -0.2, -0.17, 0.82, 1.15)),
        ("preto", (-0.04, 0.04, -0.2, -0.14, 0.76, 0.82)),
    ]),
    "tv": dict(nome="Rack com TV", curto="TV", cat="Móveis", size=(1.6, 0.4), parts=[
        ("moveis", (-0.8, 0.8, -0.2, 0.2, 0.0, 0.45)),
        ("preto", (-0.65, 0.65, -0.12, -0.06, 0.5, 1.2)),
    ]),
    "geladeira": dict(nome="Geladeira", curto="Geladeira", cat="Móveis", size=(0.7, 0.7), parts=[
        ("branco", (-0.35, 0.35, -0.35, 0.35, 0.0, 1.8)),
        ("preto", (0.24, 0.28, 0.30, 0.35, 0.95, 1.5)),
    ]),
    "bancada": dict(nome="Bancada de cozinha", curto="Bancada", cat="Móveis", size=(1.8, 0.65), parts=[
        ("moveis", (-0.9, 0.9, -0.325, 0.325, 0.0, 0.9)),
        ("granito", (-0.92, 0.92, -0.34, 0.34, 0.9, 0.94)),
    ]),
    "vaso": dict(nome="Vaso sanitário", curto="Vaso", cat="Móveis", size=(0.4, 0.66), parts=[
        ("branco", (-0.18, 0.18, -0.33, -0.05, 0.0, 0.4)),
        ("branco", (-0.18, 0.18, -0.05, 0.33, 0.0, 0.38)),
        ("branco", (-0.18, 0.18, -0.33, -0.1, 0.4, 0.8)),
    ]),
    "pia": dict(nome="Pia de banheiro", curto="Pia", cat="Móveis", size=(0.6, 0.45), parts=[
        ("moveis", (-0.3, 0.3, -0.225, 0.225, 0.0, 0.8)),
        ("branco", (-0.3, 0.3, -0.225, 0.225, 0.8, 0.85)),
    ]),
    "banheira": dict(nome="Banheira", curto="Banheira", cat="Móveis", size=(1.7, 0.75), parts=[
        ("branco", (-0.85, 0.85, -0.375, 0.375, 0.0, 0.55)),
        ("vidro", (-0.75, 0.75, -0.28, 0.28, 0.5, 0.56)),
    ]),
    "fogao": dict(nome="Fogão", curto="Fogão", cat="Móveis", size=(0.6, 0.6), parts=[
        ("branco", (-0.3, 0.3, -0.3, 0.28, 0.0, 0.85)),
        ("preto", (-0.3, 0.3, -0.3, 0.28, 0.85, 0.88)),
        ("preto", (-0.24, 0.24, 0.28, 0.30, 0.12, 0.6)),
        ("preto", (-0.2, -0.05, -0.2, -0.05, 0.88, 0.9)), ("preto", (0.05, 0.2, -0.2, -0.05, 0.88, 0.9)),
        ("preto", (-0.2, -0.05, 0.0, 0.15, 0.88, 0.9)), ("preto", (0.05, 0.2, 0.0, 0.15, 0.88, 0.9)),
    ]),
    "microondas": dict(nome="Micro-ondas (suba o plano para pôr na bancada)", curto="Micro-on.", cat="Móveis",
                       size=(0.5, 0.4), parts=[
        ("preto", (-0.25, 0.25, -0.2, 0.2, 0.0, 0.3)),
        ("vidro", (-0.2, 0.08, 0.2, 0.21, 0.05, 0.25)),
        ("branco", (0.12, 0.22, 0.2, 0.21, 0.05, 0.25)),
    ]),
    "pia_cozinha": dict(nome="Pia de cozinha", curto="Pia coz.", cat="Móveis", size=(1.8, 0.65), parts=[
        ("moveis", (-0.9, 0.9, -0.325, 0.325, 0.0, 0.9)),
        ("granito", (-0.92, 0.92, -0.34, 0.34, 0.9, 0.94)),
        ("branco", (-0.4, 0.4, -0.2, 0.2, 0.94, 0.96)),
        ("preto", (-0.02, 0.02, -0.3, -0.26, 0.94, 1.2)),
        ("preto", (-0.02, 0.02, -0.3, -0.1, 1.16, 1.2)),
    ]),
    "armario_cozinha": dict(nome="Armário suspenso (fica a 1,4 m do plano)", curto="Armário", cat="Móveis",
                            size=(0.9, 0.4), parts=[
        ("moveis", (-0.45, 0.45, -0.2, 0.2, 1.4, 2.1)),
        ("preto", (-0.03, 0.03, 0.2, 0.22, 1.5, 1.7)),
    ]),
    "lixeira": dict(nome="Lixeira", curto="Lixeira", cat="Decoração", size=(0.3, 0.3), parts=[
        ("preto", (-0.15, 0.15, -0.15, 0.15, 0.0, 0.45)),
        ("granito", (-0.17, 0.17, -0.17, 0.17, 0.45, 0.48)),
    ]),
    "chuveiro": dict(nome="Chuveiro com box de vidro", curto="Chuveiro", cat="Móveis", size=(0.9, 0.9), parts=[
        ("branco", (-0.45, 0.45, -0.45, 0.45, 0.0, 0.08)),
        ("vidro", (-0.45, 0.45, 0.43, 0.45, 0.08, 2.0)),
        ("vidro", (0.43, 0.45, -0.45, 0.43, 0.08, 2.0)),
        ("preto", (-0.02, 0.02, -0.45, -0.43, 0.08, 2.0)),
        ("preto", (-0.1, 0.1, -0.45, -0.3, 2.0, 2.05)),
    ]),
    "espelho": dict(nome="Espelho de chão", curto="Espelho", cat="Decoração", size=(0.8, 0.3), parts=[
        ("preto", (-0.4, 0.4, -0.15, 0.15, 0.0, 0.05)),
        ("preto", (-0.4, 0.4, -0.03, 0.03, 0.05, 1.85)),
        ("vidro", (-0.35, 0.35, 0.03, 0.04, 0.1, 1.8)),
    ]),
    "poltrona": dict(nome="Poltrona", curto="Poltrona", cat="Móveis", size=(0.9, 0.9), parts=[
        ("sofa", (-0.45, 0.45, -0.45, 0.45, 0.0, 0.4)),
        ("sofa", (-0.45, 0.45, -0.45, -0.2, 0.4, 0.95)),
        ("sofa", (-0.45, -0.3, -0.2, 0.45, 0.4, 0.62)),
        ("sofa", (0.3, 0.45, -0.2, 0.45, 0.4, 0.62)),
    ]),
    "rack": dict(nome="Rack de TV", curto="Rack", cat="Móveis", size=(1.6, 0.4), parts=[
        ("moveis", (-0.8, 0.8, -0.2, 0.2, 0.0, 0.45)),
        ("preto", (-0.01, 0.01, 0.2, 0.21, 0.05, 0.4)),
        ("preto", (-0.41, -0.39, 0.2, 0.21, 0.05, 0.4)),
        ("preto", (0.39, 0.41, 0.2, 0.21, 0.05, 0.4)),
    ]),
    "tv_tela": dict(nome="TV (suba o plano para pôr sobre o rack)", curto="TV", cat="Móveis", size=(1.3, 0.3), parts=[
        ("preto", (-0.25, 0.25, -0.12, 0.12, 0.0, 0.05)),
        ("preto", (-0.65, 0.65, -0.05, 0.0, 0.05, 0.75)),
    ]),
    "tapete": dict(nome="Tapete", curto="Tapete", cat="Decoração", size=(2.4, 1.6), flat=True, parts=[
        ("tapete", (-1.2, 1.2, -0.8, 0.8, 0.0, 0.02)),
    ]),
    "planta": dict(nome="Planta", curto="Planta", cat="Decoração", size=(0.5, 0.5), parts=[
        ("terracota", (-0.2, 0.2, -0.2, 0.2, 0.0, 0.35)),
        ("verde", (-0.25, 0.25, -0.25, 0.25, 0.35, 0.8)),
        ("verde", (-0.15, 0.15, -0.15, 0.15, 0.8, 1.05)),
    ]),
    "luminaria": dict(nome="Luminária de chão", curto="Abajur", cat="Decoração", size=(0.3, 0.3), parts=[
        ("preto", (-0.12, 0.12, -0.12, 0.12, 0.0, 0.04)),
        ("preto", (-0.02, 0.02, -0.02, 0.02, 0.04, 1.4)),
        ("cama", (-0.15, 0.15, -0.15, 0.15, 1.4, 1.7)),
    ]),
    "luminaria_teto": dict(nome="Luminária de teto (pendura abaixo do plano)", curto="Lustre",
                           cat="Decoração", size=(0.5, 0.5), flat=True, parts=[
        ("lampada", (-0.25, 0.25, -0.25, 0.25, -0.06, 0.0)),
    ]),
    "escada": dict(nome="Escada reta (1 x 4 m, sobe 3,2 m)", curto="Escada", cat="Estrutura",
                   size=(1.0, 4.0), grade=True, parts=_escada()),
    "arvore": dict(nome="Árvore", curto="Árvore", cat="Exterior", size=(1.8, 1.8), parts=[
        ("madeira", (-0.15, 0.15, -0.15, 0.15, 0.0, 1.6)),
        ("verde", (-0.9, 0.9, -0.9, 0.9, 1.6, 2.4)),
        ("verde", (-0.65, 0.65, -0.65, 0.65, 2.4, 3.0)),
        ("verde", (-0.35, 0.35, -0.35, 0.35, 3.0, 3.4)),
    ]),
    "arbusto": dict(nome="Arbusto", curto="Arbusto", cat="Exterior", size=(0.8, 0.8), parts=[
        ("verde", (-0.4, 0.4, -0.4, 0.4, 0.0, 0.7)),
    ]),
    "chamine": dict(nome="Chaminé de tijolo", curto="Chaminé", cat="Exterior", size=(0.7, 0.7), parts=[
        ("tijolo_x", (-0.35, 0.35, -0.35, -0.25, 0.0, 2.6)),
        ("tijolo_x", (-0.35, 0.35, 0.25, 0.35, 0.0, 2.6)),
        ("tijolo_y", (-0.35, -0.25, -0.25, 0.25, 0.0, 2.6)),
        ("tijolo_y", (0.25, 0.35, -0.25, 0.25, 0.0, 2.6)),
    ]),
}
for _c in CATALOG.values():
    _c["alt"] = max(b[5] for _, b in _c["parts"])
    _c["baixo"] = min(b[4] for _, b in _c["parts"])
    _c["grupo"] = "tapete" if _c.get("flat") else "movel"     # "tapete": não bloqueia nada


def footprint(kind, cx, cy, rot):
    w, d = CATALOG[kind]["size"]
    if rot % 2:
        w, d = d, w
    return (cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2)


def centro_peca(kind, rot, p):
    """Centro (x, y) da peça encaixado na grade, dado o ponto do mouse p."""
    c = CATALOG[kind]
    w, d = c["size"]
    if rot % 2:
        w, d = d, w
    if c.get("grade"):          # alinha com as células de 1 m (ex.: escada)
        def alinha(v, dim):
            return math.floor(v) + 0.5 if int(round(dim)) % 2 else float(arr(v))
        return alinha(p[0], w), alinha(p[1], d)
    return round(p[0] / GRID) * GRID, round(p[1] / GRID) * GRID


# --------------------------------------------------------------------------
# Peças do mundo
#   Cada peça é descrita por um "spec" (dicionário simples, que vai para o JSON) e
#   montada em um "item" com as malhas 3D:
#     parede : eixo x|y, a (início, m), b (linha, m), z, mat branca|tijolo,
#              var lisa|janela|porta|vao|muro|guarda
#     piso   : i, j (célula de 1 m), z (topo), mat madeira|ceramica|concreto|calcada|agua
#     telhado: x0, x1, y0, y1, z (beiral), eixo x|y (cumeeira), forma duas|uma
#     movel  : kind (catálogo), x, y, z, rot
# --------------------------------------------------------------------------
BASE_PAREDE = {"matte_paint": "parede", "drywall": "parede", "brick": "tijolo", "tile": "azulejo",
               "wallpaper": "papel"}
BASE_PISO = {"wood_planks": "piso", "polished_porcelain": "ceramica", "carpet": "carpete",
             "burnt_cement": "cimento"}
BASE_TELHADO = {"ceramic_tile": "telhado", "slate": "ardosia", "metal_panels": "metal"}


def _com_cor(base, cor):
    return f"{base}|{cor}" if cor else base


def mat_parede(s):
    """Material da parede: usa tex/cor do spec; specs antigos (mat = branca|tijolo) continuam valendo."""
    tex = s.get("tex") or ("brick" if s.get("mat") == "tijolo" else "matte_paint")
    base = BASE_PAREDE[tex]
    if base != "parede":
        base += "_" + s["eixo"]                  # tijolo_x / tijolo_y: a projeção da textura depende do eixo
    return _com_cor(base, s.get("cor"))


def mat_piso(s):
    if s.get("tex"):
        return _com_cor(BASE_PISO[s["tex"]], s.get("cor"))
    return PISO_MAT[s.get("mat", "madeira")]


def mat_telhado(s):
    if s.get("tex"):
        return _com_cor(BASE_TELHADO[s["tex"]], s.get("cor"))
    return "telhado"


def _montar_parede(s):
    ax, a, b, z, var = s["eixo"], s["a"], s["b"], s["z"], s["var"]
    mat = mat_parede(s)
    e2 = ESP / 2

    def B(p0, p1, q0, q1, c0=-e2, c1=e2):
        if ax == "x":
            return (p0, p1, b + c0, b + c1, q0, q1)
        return (b + c0, b + c1, p0, p1, q0, q1)

    alt = 1.0 if var in ("muro", "guarda") else ALT_PAREDE
    topo = z + ALT_PAREDE
    if var in ("lisa", "muro"):
        partes = [(mat, B(a - e2, a + 1 + e2, z, z + alt))]
    elif var == "guarda":
        partes = [("vidro", B(a, a + 1, z, z + 1.0, -0.03, 0.03))]
    elif var == "janela":
        partes = [(mat, B(a - e2, a + 1 + e2, z, z + 0.9)),
                  (mat, B(a - e2, a + 1 + e2, z + 2.3, topo)),
                  ("vidro", B(a, a + 1, z + 0.9, z + 2.3, -0.02, 0.02))]
    else:                                              # "vao" ou "porta"
        partes = [(mat, B(a - e2, a + 1 + e2, z + 2.2, topo))]
        if var == "porta":
            partes.append(("porta", B(a + 0.03, a + 0.97, z + 0.02, z + 2.2, -0.03, 0.03)))
    meshes = [(m, box(*bb)) for m, bb in partes]
    folha = None
    if var == "porta":                                 # a folha da porta gira na dobradiça
        hinge = (a + 0.03, b) if ax == "x" else (b, a + 0.03)
        folha = dict(base=meshes[-1][1], dob=hinge, ang=0.0, alvo=0.0, max=-95.0,
                     idx=len(meshes) - 1)
    if ax == "x":
        col = (a + 0.1, a + 0.9, b - 0.1, b + 0.1, z, z + alt)
    else:
        col = (b - 0.1, b + 0.1, a + 0.1, a + 0.9, z, z + alt)
    return dict(spec=s, meshes=meshes, bounds=[bb for _, bb in partes], colisor=col,
                grupo="parede", chave=("p", ax, a, b, round(z, 3)), folha=folha)


def _montar_piso(s):
    i, j, z = s["i"], s["j"], s["z"]
    topo = z - 0.1 if s.get("mat") == "agua" else z
    bb = (i, i + 1, j, j + 1, topo - LAJE, topo)
    return dict(spec=s, meshes=[(mat_piso(s), box(*bb))], bounds=[bb],
                colisor=(i, i + 1, j, j + 1, z - LAJE, z), grupo="piso",
                chave=("f", i, j, round(z, 3)), folha=None)


def _montar_telhado(s):
    x0, x1, y0, y1, z, eixo, forma = (s["x0"], s["x1"], s["y0"], s["y1"], s["z"],
                                      s["eixo"], s["forma"])
    ov, k, tv = 0.5, TELHADO_K, 0.2         # beiral, inclinação e espessura
    mt = mat_telhado(s)
    if eixo == "x":
        c0, c1, l0, l1 = x0, x1, y0, y1
    else:
        c0, c1, l0, l1 = y0, y1, x0, x1
    larg, meio = l1 - l0, (l0 + l1) / 2
    if forma == "duas":
        h = larg / 2 * k
        pa = [(l0 - ov, z - ov * k), (meio, z + h), (meio, z + h + tv), (l0 - ov, z - ov * k + tv)]
        pb = [(meio, z + h), (l1 + ov, z - ov * k), (l1 + ov, z - ov * k + tv), (meio, z + h + tv)]
        tri = [(l0, z), (l1, z), (meio, z + h)]
        meshes = [(mt, prisma(eixo, c0 - ov, c1 + ov, pa)),
                  (mt, prisma(eixo, c0 - ov, c1 + ov, pb)),
                  ("parede", prisma(eixo, c0, c0 + 0.2, tri)),
                  ("parede", prisma(eixo, c1 - 0.2, c1, tri))]
    else:
        h = larg * k
        pa = [(l0 - ov, z - ov * k), (l1, z + h), (l1, z + h + tv), (l0 - ov, z - ov * k + tv)]
        tri = [(l0, z), (l1, z), (l1, z + h)]
        meshes = [(mt, prisma(eixo, c0 - ov, c1 + ov, pa)),
                  ("parede", prisma(eixo, c0, c0 + 0.2, tri)),
                  ("parede", prisma(eixo, c1 - 0.2, c1, tri))]
    if eixo == "x":
        bb = (x0 - ov, x1 + ov, y0 - ov, y1 + ov, z - ov * k, z + h + tv)
    else:
        bb = (x0 - ov, x1 + ov, y0 - ov, y1 + ov, z - ov * k, z + h + tv)
    return dict(spec=s, meshes=meshes, bounds=[bb], colisor=bb, grupo="telhado",
                chave=None, folha=None)


def _montar_movel(s):
    c = CATALOG[s["kind"]]
    cx, cy, z, rot = s["x"], s["y"], s["z"], s["rot"]
    meshes, bounds = [], []
    for mat, b in c["parts"]:
        x0, x1, y0, y1, z0, z1 = rot_bounds(b, rot)
        wb = (x0 + cx, x1 + cx, y0 + cy, y1 + cy, z0 + z, z1 + z)
        bounds.append(wb)
        meshes.append((mat, box(*wb)))
    fp = footprint(s["kind"], cx, cy, rot)
    col = (fp[0], fp[1], fp[2], fp[3], z + c["baixo"], z + c["alt"])
    return dict(spec=s, meshes=meshes, bounds=bounds, colisor=col, grupo=c["grupo"],
                chave=None, folha=None)


def montar(spec):
    return {"parede": _montar_parede, "piso": _montar_piso,
            "telhado": _montar_telhado, "movel": _montar_movel}[spec["tipo"]](spec)


def nome_item(it):
    s = it["spec"]
    if s["tipo"] == "movel":
        return CATALOG[s["kind"]]["nome"]
    if s["tipo"] == "parede":
        return "Parede (" + s["var"] + ")"
    if s["tipo"] == "piso":
        return "Piso (" + str(s.get("mat") or s.get("tex")) + ")"
    return "Telhado"


# --------------------------------------------------------------------------
# O mundo: lista de peças + índices para checar colisões rápido
# --------------------------------------------------------------------------
PLACED = []          # todas as peças
HIST = []            # histórico para desfazer
IDX_PISO = {}        # chave -> piso
IDX_PAREDE = {}      # chave -> parede
SOLIDOS = []         # móveis, escadas, etc. (grupo "movel")
PORTAS = []          # paredes com porta (folha animada)


def sujar(item):
    for mat, _ in item["meshes"]:
        state["sujo"].add(mat)


def adicionar(item):
    PLACED.append(item)
    g = item["grupo"]
    if g == "piso":
        IDX_PISO[item["chave"]] = item
    elif g == "parede":
        IDX_PAREDE[item["chave"]] = item
    elif g == "movel":
        SOLIDOS.append(item)
    if item["folha"]:
        PORTAS.append(item)
    sujar(item)


def remover(item):
    for i, it in enumerate(PLACED):
        if it is item:
            PLACED.pop(i)
            break
    g = item["grupo"]
    if g == "piso":
        IDX_PISO.pop(item["chave"], None)
    elif g == "parede":
        IDX_PAREDE.pop(item["chave"], None)
    elif g == "movel":
        for i, it in enumerate(SOLIDOS):
            if it is item:
                SOLIDOS.pop(i)
                break
    if item["folha"]:
        for i, it in enumerate(PORTAS):
            if it is item:
                PORTAS.pop(i)
                break
    if state["selected"] is item:
        state["selected"] = None
        try:
            plotter.remove_actor("selecao")
        except Exception:
            pass
    sujar(item)


def index_of(item):
    return next(i for i, it in enumerate(PLACED) if it is item)


def pode_adicionar(item):
    g = item["grupo"]
    if g in ("telhado", "tapete"):
        return True
    if g == "piso":
        return item["chave"] not in IDX_PISO
    c = item["colisor"]
    if g == "parede":
        if item["chave"] in IDX_PAREDE:
            return False
        return not any(overlap3(c, s["colisor"]) for s in SOLIDOS)
    if any(overlap3(c, p["colisor"]) for p in IDX_PAREDE.values()):
        return False
    return not any(overlap3(c, s["colisor"]) for s in SOLIDOS)


def desfazer_acao(a):
    t = a[0]
    if t == "add":
        remover(a[1])
    elif t == "del":
        adicionar(a[1])
    elif t == "mov":
        remover(a[2])
        adicionar(a[1])
    elif t == "lote":
        for x in reversed(a[1]):
            desfazer_acao(x)


def limpar_mundo():
    PLACED.clear()
    HIST.clear()
    IDX_PISO.clear()
    IDX_PAREDE.clear()
    SOLIDOS.clear()
    PORTAS.clear()
    state["selected"] = None
    state["grab"] = None
    state["dragging"] = False
    state["portas"] = False


# --------------------------------------------------------------------------
# Corte (clipping) - mantém o lado negativo do plano
# --------------------------------------------------------------------------
CUT_MODES = [("eixo X", (1.0, 0.0, 0.0)), ("eixo Y", (0.0, 1.0, 0.0)),
             ("eixo Z", (0.0, 0.0, 1.0)), ("sem corte", None)]
corte_ativo = {"on": False}      # começa sem corte: a tecla C liga
CUT = {"n": np.array([1.0, 0.0, 0.0]), "o": CENTRO.copy(), "i": 3}


def clip_keep_negative(malha, n, o):
    c = malha.clip_closed_surface(normal=n, origin=o)
    if c.n_points == 0:
        return None
    if ((c.points - o) @ n).max() > 1e-4:          # manteve o lado errado: inverte
        c = malha.clip_closed_surface(normal=-n, origin=o)
        if c.n_points == 0:
            return None
    return c


def faixa_d(b, n, o):
    """Menor e maior distância (com sinal) de uma caixa envolvente ao plano de corte."""
    lo = hi = 0.0
    for i in range(3):
        c0, c1 = n[i] * (b[2 * i] - o[i]), n[i] * (b[2 * i + 1] - o[i])
        lo += min(c0, c1)
        hi += max(c0, c1)
    return lo, hi


DESENHADOS: set = set()      # materiais que têm um ator na cena agora


def nivel_do_item(it):
    """Em que andar a peça está (0 = térreo), pela altura da sua base."""
    return int(math.floor((it["spec"].get("z", 0.0) + 0.05) / ALT_ANDAR))


def item_visivel(it):
    """No modo construção, o que está acima do andar atual fica escondido (como no The Sims)."""
    if state["modo"] != "construir":
        return True
    s, n = it["spec"], state["nivel"]
    if s["tipo"] == "telhado":
        return state["mostrar_telhado"] and s["z"] <= (n + 1) * ALT_ANDAR + 0.011
    return nivel_do_item(it) <= n


def malhas_do_material(nome):
    ms = []
    for it in PLACED:
        if not item_visivel(it):
            continue
        for mat, m in it["meshes"]:
            if mat == nome:
                ms.append(m)
    return ms


def materiais_em_uso():
    """Todos os nomes de material: os fixos, os usados pelas peças (inclui 'base|#cor') e os já desenhados."""
    nomes = set(STYLE) | set(DESENHADOS)
    for it in PLACED:
        for mat, _ in it["meshes"]:
            nomes.add(mat)
    return nomes


def desenhar_material(nome):
    """Aplica o corte atual às malhas do material e (re)desenha o ator dele."""
    n, raw = CUT["n"], CUT["o"]
    o = raw if corte_ativo["on"] else raw + n * 1e3   # plano longe: nada é cortado
    eps = 1e-6
    pedacos = []
    for m in malhas_do_material(nome):
        lo, hi = faixa_d(m.bounds, n, o)
        if hi <= eps:                                # inteira no lado mantido
            pedacos.append(m)
        elif lo >= -eps:                             # inteira no lado removido
            continue
        else:                                        # atravessada pelo plano
            c = clip_keep_negative(m, n, o)
            if c is not None:
                pedacos.append(c)
    if not pedacos:
        DESENHADOS.discard(nome)
        try:
            plotter.remove_actor(nome)
        except Exception:
            pass
        return
    malha = (pedacos[0] if len(pedacos) == 1
             else pv.merge(pedacos, merge_points=False).extract_surface())
    base, _, cor = nome.partition("|")            # "tijolo_x|#C98B5A" -> base "tijolo_x", cor "#C98B5A"
    estilo = dict(STYLE[base])
    if cor:
        estilo["color"] = cor
    if TEXTURAS and base in MAPA:
        textura = textura_para(base, cor or None)
        if textura is not None:
            _, plano, s = MAPA[base]
            malha = mapear(malha, plano, s)
            estilo.pop("color", None)
            estilo["texture"] = textura
    DESENHADOS.add(nome)
    plotter.add_mesh(malha, name=nome, smooth_shading=False, reset_camera=False,
                     pickable=False, **estilo)


def update_cut(normal, origin):
    CUT["n"], CUT["o"] = np.asarray(normal, float), np.asarray(origin, float)
    state["sujo"].clear()
    for nome in sorted(materiais_em_uso()):
        desenhar_material(nome)
    aplicar_props_noite()


def redesenhar_sujos():
    """Redesenha só os materiais que mudaram (várias edições viram um redesenho só)."""
    if not state["sujo"]:
        return False
    for nome in sorted(state["sujo"]):
        desenhar_material(nome)
    state["sujo"].clear()
    aplicar_props_noite()
    plotter.render()
    return True


def refresh():
    update_cut(CUT["n"], CUT["o"])
    plotter.render()


def ponto_visivel(p):
    """O ponto está no lado da casa que não foi cortado?"""
    if not corte_ativo["on"]:
        return True
    return float((p - CUT["o"]) @ CUT["n"]) <= 1e-6


# --------------------------------------------------------------------------
# Cena
# --------------------------------------------------------------------------
etapa("Criando a cena...")
plotter = pv.Plotter(window_size=(1366, 820), title="Lume Arquitetura - Construtor 3D",
                     lighting="none")
plotter.set_background("#cfe6f7", top="#5aa2e0")
plotter.enable_depth_peeling()          # transparência correta do vidro
plotter.enable_anti_aliasing("fxaa")    # (fxaa convive com as sombras; ssaa não)

_render_real = plotter.render


def renderizar_agora():
    """Desenha um quadro AGORA. O resto do programa só "pede" o desenho (veja o laço principal)."""
    state["render_pedido"] = False
    _render_real()


def _pedir_render(*args, **kwargs):
    state["render_pedido"] = True


def _luz(pos, foco, cor, intensidade, cone=None):
    luz = pv.Light(position=pos, focal_point=foco, color=cor, intensity=intensidade,
                   light_type="scene light")
    if cone is not None:
        luz.positional = True
        luz.cone_angle = cone
    plotter.add_light(luz)
    return luz


# Luzes: sol, lua, preenchimento (acompanha a câmera) e duas luzes internas
SOL = _luz((40, -30, 50), tuple(CENTRO), "#fff4e0", 1.0, cone=16)
LUA = _luz((-35, 25, 45), tuple(CENTRO), "#9db8ff", 0.0, cone=30)
FILL = pv.Light(light_type="headlight", intensity=0.3)
plotter.add_light(FILL)
LUZES_INT = [_luz((5, 4, 2.9), (5, 4, 0), "#ffcf8a", 0.0, cone=85),
             _luz((5, 4, 6.1), (5, 4, 3.3), "#ffcf8a", 0.0, cone=85)]

# Terreno gramado (não é cortado)
gramado = pv.Plane(center=(5, 4, -0.31), direction=(0, 0, 1), i_size=80, j_size=80)
if GRAMA is not None:
    gramado = gramado.texture_map_to_plane(origin=(0, 0, -0.31), point_u=(3, 0, -0.31),
                                           point_v=(0, 3, -0.31))
    plotter.add_mesh(gramado, texture=GRAMA, pickable=False)
else:
    plotter.add_mesh(gramado, color="#8fbf7a", pickable=False)


# --------------------------------------------------------------------------
# Céu, sol, noite, sombras, portas
# --------------------------------------------------------------------------
def aplicar_props_noite():
    """Luminárias e janelas "acendem" à noite."""
    noite = state["noite"]
    atores = plotter.renderer.actors
    opaco = state["sombras"]          # o passe de sombras do VTK só desenha objetos OPACOS
    ator = atores.get("lampada")
    if ator is not None:
        ator.prop.color = mix("#e9e4d6", "#fff0b0", noite)
        ator.prop.ambient = noite
        ator.prop.diffuse = 1.0 - 0.8 * noite
    ator = atores.get("vidro")
    if ator is not None:
        ator.prop.color = mix("#6f9fbf" if opaco else "#9fd3f2", "#ffdc9a", noite)
        ator.prop.opacity = 1.0 if opaco else 0.35 + 0.25 * noite
        ator.prop.ambient = 0.7 * noite
    ator = atores.get("agua")
    if ator is not None:
        ator.prop.opacity = 1.0 if opaco else 0.85


def _ligar_luz(luz, intensidade):
    luz.intensity = intensidade
    try:
        if intensidade > 0.02:
            luz.switch_on()
        else:
            luz.switch_off()
    except Exception:
        pass


def atualizar_ceu():
    """Posiciona o sol (e a lua) conforme a hora e ajusta cores e luzes."""
    a = (state["hora"] % 24 - 6.0) / 12.0 * math.pi      # 6h = nascer, 12h = meio-dia, 18h = pôr
    s = math.sin(a)
    dia = float(np.clip((s + 0.08) / 0.4, 0.0, 1.0))
    por = float(np.clip(1.0 - abs(s - 0.02) / 0.25, 0.0, 1.0))
    state["noite"] = 1.0 - dia
    d = np.array([math.cos(a), -0.55, max(s, 0.08)])
    d /= np.linalg.norm(d)
    SOL.position = tuple(CENTRO + 60.0 * d)
    SOL.focal_point = tuple(CENTRO)
    SOL.color = mix("#ff9a4d", "#fff6e6", s / 0.5)
    _ligar_luz(SOL, 1.05 * dia)               # luzes apagadas saem do cálculo de sombras
    _ligar_luz(LUA, 0.4 * (1.0 - dia))
    FILL.intensity = 0.14 + 0.16 * dia
    for luz in LUZES_INT:
        _ligar_luz(luz, 0.9 * (1.0 - dia))
    topo = mix(mix("#04060d", "#5aa2e0", dia), "#7a5c8c", 0.35 * por)
    base = mix(mix("#10182b", "#cfe6f7", dia), "#f4a259", 0.8 * por)
    plotter.set_background(base, top=topo)
    aplicar_props_noite()


def alternar_sombras(ligar=None):
    ligar = (not state["sombras"]) if ligar is None else ligar
    try:
        if ligar:
            plotter.enable_shadows()
        else:
            plotter.disable_shadows()
        state["sombras"] = ligar
        state["msg"] = ""
    except Exception:
        state["sombras"] = False
        state["msg"] = "Sombras indisponíveis neste computador."
    aplicar_props_noite()                     # vidro e água ficam opacos com sombras
    hud()
    plotter.render()


HORAS_MARCANTES = [8.0, 12.0, 17.5, 19.5, 22.0]


def proxima_hora():
    maiores = [h for h in HORAS_MARCANTES if h > state["hora"] % 24 + 0.01]
    state["hora"] = maiores[0] if maiores else HORAS_MARCANTES[0]
    atualizar_ceu()
    hud()
    plotter.render()


def alternar_ciclo():
    state["ciclo"] = not state["ciclo"]
    hud()


def malha_folha(f):
    if abs(f["ang"]) < 1e-6:
        return f["base"]
    return f["base"].rotate_z(f["ang"], point=(f["dob"][0], f["dob"][1], 0.0), inplace=False)


def abrir_portas(abrir=None):
    abrir = (not state["portas"]) if abrir is None else abrir
    state["portas"] = abrir
    for it in PORTAS:
        it["folha"]["alvo"] = it["folha"]["max"] if abrir else 0.0


def animar_portas(dt):
    mexeu = False
    for it in PORTAS:
        f = it["folha"]
        dif = f["alvo"] - f["ang"]
        if abs(dif) > 1e-3:
            passo = 140.0 * dt
            f["ang"] += max(-passo, min(passo, dif))
            nova = malha_folha(f)
            it["meshes"][f["idx"]] = ("porta", nova)
            mexeu = True
    if mexeu:
        desenhar_material("porta")
    return mexeu


# --------------------------------------------------------------------------
# Câmera livre ("fantasma") e câmera órbita
# --------------------------------------------------------------------------
cam = dict(mode="voar", pos=np.array([16.0, -14.0, 10.0]), yaw=0.0, pitch=0.0,
           az=0.0, el=0.5, dist=25.0, alvo=CENTRO.copy())


def fwd(yaw, pitch):
    return np.array([math.cos(pitch) * math.cos(yaw),
                     math.cos(pitch) * math.sin(yaw),
                     math.sin(pitch)])


def olhar_para(pos, alvo):
    v = np.asarray(alvo, float) - np.asarray(pos, float)
    cam["yaw"] = math.atan2(v[1], v[0])
    cam["pitch"] = math.atan2(v[2], math.hypot(v[0], v[1]))


def posicao_atual():
    if cam["mode"] == "voar":
        return cam["pos"].copy()
    d = np.array([math.cos(cam["el"]) * math.cos(cam["az"]),
                  math.cos(cam["el"]) * math.sin(cam["az"]),
                  math.sin(cam["el"])])
    return cam["alvo"] + cam["dist"] * d


def aplicar_camera():
    c = plotter.camera
    pos = posicao_atual()
    if cam["mode"] == "voar":
        alvo = pos + fwd(cam["yaw"], cam["pitch"])
        c.view_angle = 65.0
    else:
        alvo = cam["alvo"]
        c.view_angle = 40.0
    c.position = tuple(pos)
    c.focal_point = tuple(alvo)
    c.up = (0.0, 0.0, 1.0)
    c.clipping_range = (0.1, 400.0)
    plotter.render()


def trocar_camera():
    cancelar_voo()
    pos = posicao_atual()
    if cam["mode"] == "voar":
        cam["alvo"] = CENTRO.copy()
        v = pos - cam["alvo"]
        cam["dist"] = float(np.linalg.norm(v))
        cam["az"] = math.atan2(v[1], v[0])
        cam["el"] = math.asin(max(-1.0, min(1.0, v[2] / cam["dist"])))
        cam["mode"] = "orbita"
    else:
        cam["pos"] = pos
        olhar_para(pos, cam["alvo"])
        cam["mode"] = "voar"
    hud()
    aplicar_camera()


def olhar(dx, dy):
    if cam["mode"] == "voar":
        cam["yaw"] -= dx * 0.004
        cam["pitch"] = float(np.clip(cam["pitch"] + dy * 0.004, -1.5, 1.5))
    else:
        cam["az"] -= dx * 0.005
        cam["el"] = float(np.clip(cam["el"] - dy * 0.005, -0.05, 1.5))
    aplicar_camera()


def roda(sentido, rapido):
    cancelar_voo()
    if cam["mode"] == "voar":
        passo = 2.4 if rapido else 0.8
        cam["pos"] = cam["pos"] + fwd(cam["yaw"], cam["pitch"]) * sentido * passo
        cam["pos"][2] = max(cam["pos"][2], 0.2)
    else:
        cam["dist"] = float(np.clip(cam["dist"] * (0.9 if sentido > 0 else 1.1), 2.0, 90.0))
    aplicar_camera()
    state["previa_suja"] = True          # a pré-visualização é refeita no máximo ~16x por segundo


TECLAS_MOV = {"w", "a", "s", "d", "r", "f", "space", "control_l", "control_r"}


def mover_camera(dt):
    """Move a câmera enquanto as teclas estão apertadas."""
    k = state["keys"]
    if not k & TECLAS_MOV:
        return
    cancelar_voo()
    vel = 5.0 * dt * (3.0 if k & {"shift_l", "shift_r"} else 1.0)
    if cam["mode"] == "voar":
        frente = fwd(cam["yaw"], cam["pitch"])
        direita = np.array([math.sin(cam["yaw"]), -math.cos(cam["yaw"]), 0.0])
    else:
        frente = np.array([-math.cos(cam["az"]), -math.sin(cam["az"]), 0.0])
        direita = np.array([math.sin(cam["az"]), -math.cos(cam["az"]), 0.0])
    mov = np.zeros(3)
    if "w" in k:
        mov += frente
    if "s" in k:
        mov -= frente
    if "d" in k:
        mov += direita
    if "a" in k:
        mov -= direita
    if "r" in k or "space" in k:                       # Espaço (ou R): sobe
        mov[2] += 1.0
    if "f" in k or "control_l" in k or "control_r" in k:   # Ctrl (ou F): desce
        mov[2] -= 1.0
    if cam["mode"] == "voar":
        cam["pos"] = cam["pos"] + mov * vel
        cam["pos"][2] = max(cam["pos"][2], 0.2)
    else:
        cam["alvo"] = cam["alvo"] + mov * vel
    aplicar_camera()
    state["previa_suja"] = True          # a pré-visualização é refeita no máximo ~16x por segundo


# --------------------------------------------------------------------------
# Voos da câmera: transições entre vistas e tour automático
# --------------------------------------------------------------------------
def catmull(pts, u):
    """Curva suave (Catmull-Rom) passando por todos os pontos; u vai de 0 a len(pts)-1."""
    i = min(int(u), len(pts) - 2)
    t = u - i
    p0, p1 = pts[max(i - 1, 0)], pts[i]
    p2, p3 = pts[i + 1], pts[min(i + 2, len(pts) - 1)]
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2
                  + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)


def iniciar_voo(pos, alvo, dur, suave=True, eventos=(), fim=None, tour=False):
    state["voo"] = dict(
        pos=[np.asarray(p, float) for p in pos], alvo=[np.asarray(a, float) for a in alvo],
        t0=time.perf_counter(), dur=dur, suave=suave,
        eventos=sorted(eventos, key=lambda e: e[0]), ok=set(), fim=fim, tour=tour)


def cancelar_voo():
    if state["voo"] is not None:
        state["voo"] = None
        hud()


def passo_voo(agora):
    v = state["voo"]
    prog = (agora - v["t0"]) / v["dur"]
    acabou = prog >= 1.0
    prog = min(prog, 1.0)
    s = prog * prog * (3 - 2 * prog) if v["suave"] else prog
    u = s * (len(v["pos"]) - 1)
    pos, alvo = catmull(v["pos"], u), catmull(v["alvo"], u)
    cam["mode"] = "voar"
    cam["pos"] = pos
    olhar_para(pos, alvo)
    if v["tour"]:
        state["hora"] = 9.0 + 11.5 * prog          # o dia passa durante o tour
        atualizar_ceu()
    for i, (ue, fn) in enumerate(v["eventos"]):
        if u >= ue and i not in v["ok"]:
            v["ok"].add(i)
            fn()
    aplicar_camera()
    if acabou:
        state["voo"] = None
        if v["fim"]:
            v["fim"]()
        hud()


# Vistas prontas (F1 a F5). corte = (eixo 0/1/2, origem) ou None
VISTAS = {
    "fachada": dict(titulo="Fachada", pos=(5, -18, 4.5), alvo=(5, 0, 3.4), corte=None),
    "corte_lateral": dict(titulo="Corte longitudinal (eixo X)", pos=(32, 4, 3.8),
                          alvo=(5, 4, 3.4), corte=(0, (5.0, 4.0, 3.2))),
    "planta_terreo": dict(titulo="Planta do térreo (corte em Z)", pos=(5, -1.5, 22),
                          alvo=(5, 4, 0), corte=(2, (5.0, 4.0, 2.6))),
    "planta_superior": dict(titulo="Planta do andar superior (corte em Z)", pos=(5, -1.5, 22),
                            alvo=(5, 4, 3), corte=(2, (5.0, 4.0, 5.8))),
    "aerea": dict(titulo="Vista aérea com corte", pos=(24, -17, 13),
                  alvo=(4, 4, 3.5), corte=(0, tuple(CENTRO))),
}
TECLAS_VISTAS = {"f1": "fachada", "f2": "corte_lateral", "f3": "planta_terreo",
                 "f4": "planta_superior", "f5": "aerea"}

# Vistas do relatório (as cinco acima + extras)
VISTAS_RELATORIO = [
    "fachada", "corte_lateral",
    ("corte_transversal", dict(titulo="Corte transversal (eixo Y)", pos=(5, 32, 3.8),
                               alvo=(5, 4, 3.4), corte=(1, (5.0, 4.0, 3.2)))),
    "planta_terreo", "planta_superior", "aerea",
    ("interior_sala", dict(titulo="Interior: sala de estar", pos=(4.5, 1.1, 1.65),
                           alvo=(1.0, 2.6, 1.0), corte=None)),
    ("noite_fachada", dict(titulo="Fachada à noite", pos=(5, -18, 4.5), alvo=(5, 0, 3.4),
                           corte=None, hora=21.5)),
    ("noite_corte", dict(titulo="Corte à noite (luzes internas)", pos=(32, 4, 3.8),
                         alvo=(5, 4, 3.4), corte=(0, (5.0, 4.0, 3.2)), hora=21.5)),
]


def aplicar_corte_vista(c):
    if c is None:
        corte_ativo["on"] = False
        CUT["i"] = 3
        update_cut(CUT["n"], CUT["o"])
    else:
        eixo, origem = c
        corte_ativo["on"] = True
        CUT["i"] = eixo
        update_cut(CUT_MODES[eixo][1], origem)


def ir_para_vista(chave):
    v = VISTAS[chave]
    cancelar_voo()
    aplicar_corte_vista(v["corte"])
    if cam["mode"] != "voar":
        cam["pos"] = posicao_atual()
        olhar_para(cam["pos"], cam["alvo"])
        cam["mode"] = "voar"
    pos0 = cam["pos"].copy()
    alvo0 = pos0 + fwd(cam["yaw"], cam["pitch"]) * 10.0
    iniciar_voo([pos0, v["pos"]], [alvo0, v["alvo"]], dur=1.4, suave=True)
    state["msg"] = v["titulo"]
    hud()


# Tour pela Casa Modelo: (posição da câmera, para onde ela olha)
TOUR = [
    ((15, -13, 5.5), (5, 1, 2.5)),          # 0  fachada, de longe
    ((5, -10, 3.2), (5, 0, 2.2)),           # 1
    ((-8, -5, 4.5), (3, 3, 2.6)),           # 2  lateral esquerda
    ((-7, 12, 6.5), (5, 4, 2.6)),           # 3  fundos
    ((13, 14, 6.5), (5, 4, 2.6)),           # 4
    ((15, -3, 3.5), (5, 1, 2.2)),           # 5  lateral direita
    ((4.6, -6, 1.7), (4.5, 0, 1.5)),        # 6  aproximando da porta
    ((4.5, -1.0, 1.7), (4.5, 3.5, 1.4)),    # 7  entrando
    ((4.5, 1.6, 1.7), (3.5, 3.5, 1.4)),     # 8  sala
    ((3.5, 2.4, 1.7), (3.5, 5.5, 2.4)),     # 9  base da escada
    ((3.5, 3.6, 2.3), (3.5, 6.5, 3.4)),     # 10 subindo
    ((3.5, 5.0, 3.3), (3.5, 7.6, 4.6)),     # 11
    ((3.5, 6.4, 4.3), (3.5, 7.8, 5.2)),     # 12
    ((3.5, 7.45, 4.9), (2.0, 6.0, 4.9)),    # 13 andar superior
    ((2.5, 7.4, 4.95), (1.4, 4.0, 4.4)),    # 14
    ((2.4, 5.0, 4.95), (1.4, 3.0, 4.2)),    # 15 quarto
    ((2.2, 3.4, 5.8), (6.0, 3.0, 4.0)),     # 16 sobe
    ((14, -12, 11), (5, 4, 3.5)),           # 17 final: vista de cima
]
TOUR_EXTERNO = TOUR[:6] + [TOUR[-1]]


def iniciar_tour():
    cancelar_voo()
    aplicar_corte_vista(None)
    state["ciclo"] = False
    abrir_portas(False)
    fim = lambda: aviso("Tour terminado. N muda a hora, C muda o corte.")
    if state["modelo"]:
        iniciar_voo([p for p, _ in TOUR], [a for _, a in TOUR], dur=80.0, suave=False, tour=True,
                    eventos=[(6.0, lambda: abrir_portas(True)),
                             (16.0, lambda: aplicar_corte_vista((0, tuple(CENTRO)))),
                             (16.6, lambda: abrir_portas(False))], fim=fim)
    else:
        iniciar_voo([p for p, _ in TOUR_EXTERNO], [a for _, a in TOUR_EXTERNO], dur=40.0,
                    suave=False, tour=True,
                    eventos=[(5.5, lambda: aplicar_corte_vista((0, tuple(CENTRO))))], fim=fim)
    aviso("Tour iniciado (qualquer tecla de movimento ou Esc cancela)")


# --------------------------------------------------------------------------
# Relatório automático (imagens para o trabalho escrito)
# --------------------------------------------------------------------------
def gerar_relatorio():
    cancelar_voo()
    pasta = os.path.join(PASTA, time.strftime("relatorio_lume_%Y%m%d_%H%M%S"))
    os.makedirs(pasta, exist_ok=True)
    salvo = dict(mode=cam["mode"], pos=posicao_atual(), yaw=cam["yaw"], pitch=cam["pitch"],
                 on=corte_ativo["on"], i=CUT["i"], n=CUT["n"].copy(), o=CUT["o"].copy(),
                 hora=state["hora"], ciclo=state["ciclo"], alvo=cam["alvo"].copy(),
                 az=cam["az"], el=cam["el"], dist=cam["dist"])
    state["ciclo"] = False
    limpar_previa()
    ocultar_ui()
    legendas = []
    for idx, item in enumerate(VISTAS_RELATORIO, start=1):
        chave, v = (item, VISTAS[item]) if isinstance(item, str) else item
        aplicar_corte_vista(v["corte"])
        state["hora"] = v.get("hora", 14.0)
        atualizar_ceu()
        cam["mode"] = "voar"
        cam["pos"] = np.asarray(v["pos"], float)
        olhar_para(cam["pos"], v["alvo"])
        aplicar_camera()
        renderizar_agora()
        arquivo = os.path.join(pasta, f"{idx:02d}_{chave}.png")
        try:
            plotter.screenshot(arquivo)
            legendas.append(f"{os.path.basename(arquivo)}: {v['titulo']}")
        except Exception:
            legendas.append(f"{chave}: não foi possível salvar a imagem")
    # volta ao estado anterior
    cam.update(mode=salvo["mode"], pos=salvo["pos"], yaw=salvo["yaw"], pitch=salvo["pitch"],
               alvo=salvo["alvo"], az=salvo["az"], el=salvo["el"], dist=salvo["dist"])
    corte_ativo["on"] = salvo["on"]
    CUT["i"] = salvo["i"]
    update_cut(salvo["n"], salvo["o"])
    state["hora"], state["ciclo"] = salvo["hora"], salvo["ciclo"]
    atualizar_ceu()
    aplicar_camera()
    with open(os.path.join(pasta, "legendas.txt"), "w", encoding="utf-8") as f:
        f.write("Lume Arquitetura - Construtor 3D\n\n" + "\n".join(legendas) + "\n")
    restaurar_ui()
    aviso(f"Relatório salvo em {os.path.basename(pasta)}/ ({len(legendas)} imagens)")


# --------------------------------------------------------------------------
# Ferramentas (itens do inventário)
# --------------------------------------------------------------------------
CATEGORIAS = ["Ferramentas", "Estrutura", "Telhado", "Pintura", "Móveis", "Decoração", "Exterior"]
FERRAMENTAS = {}


def _f(id_, nome, curto, cat, cor, modo, info, dica, **kw):
    FERRAMENTAS[id_] = dict(id=id_, nome=nome, curto=curto, cat=cat, cor=cor, modo=modo,
                            info=info, dica=dica, **kw)


_f("mao", "Mão (selecionar e mover)", "Mão", "Ferramentas", "#5b6b7a", "mao", "selecion.",
   "Clique seleciona | arraste move móveis | G gira | Delete apaga")
_f("demolir", "Demolir", "Demolir", "Ferramentas", "#b23b3b", "demolir", "apagar",
   "Clique (ou arraste) sobre qualquer peça para apagar")
_f("comodo", "Cômodo (paredes + piso)", "Cômodo", "Estrutura", "#e8dcc8", "area", "retângulo",
   "Arraste um retângulo na grade: cria 4 paredes e o piso (cores na paleta à esquerda)",
   acao="comodo", paleta=["walls", "floors"])
_f("parede_b", "Parede", "Parede", "Estrutura", "#f3efe6", "linha", "linha",
   "Arraste ao longo das linhas da grade para levantar paredes (textura e cor na paleta)",
   var="lisa", paleta=["walls"])
_f("muro", "Muro baixo (1 m)", "Muro", "Estrutura", "#cfc8b8", "linha", "linha",
   "Arraste ao longo da grade: muro de 1 m (textura e cor na paleta)", var="muro", paleta=["walls"])
_f("guarda", "Guarda-corpo de vidro", "Guarda", "Estrutura", "#9fd3f2", "linha", "linha",
   "Arraste ao longo da grade: guarda-corpo de vidro", var="guarda")
_f("janela", "Janela", "Janela", "Estrutura", "#9fd3f2", "anexo", "na parede",
   "Clique numa parede para trocar o trecho por uma janela", var="janela")
_f("porta", "Porta (abre com a tecla O)", "Porta", "Estrutura", "#7a4b2e", "anexo", "na parede",
   "Clique numa parede para trocar o trecho por uma porta", var="porta")
_f("vao", "Vão livre (arco)", "Vão", "Estrutura", "#bfb5a5", "anexo", "na parede",
   "Clique numa parede para abrir um vão sem porta", var="vao")
_f("fechar", "Parede lisa (fechar vão)", "Fechar", "Estrutura", "#f3efe6", "anexo", "na parede",
   "Clique numa janela/porta/vão para voltar a ser parede lisa", var="lisa")
_f("piso", "Piso (textura e cor na paleta)", "Piso", "Estrutura", "#c9a77d", "area", "retângulo",
   "Arraste um retângulo: piso com a textura e a cor da paleta", acao="piso", paleta=["floors"])
_f("laje", "Laje de concreto (teto)", "Laje", "Estrutura", "#b8b5ad", "area", "retângulo",
   "Arraste um retângulo: laje de concreto (use no topo das paredes)", acao="piso", mat="concreto")
_f("calcada", "Calçada", "Calçada", "Estrutura", "#bdb8ad", "area", "retângulo",
   "Arraste um retângulo: calçada", acao="piso", mat="calcada")
_f("piscina", "Piscina", "Piscina", "Estrutura", "#3f8fd8", "area", "retângulo",
   "Arraste um retângulo: lâmina d'água", acao="piso", mat="agua")
_f("telhado2", "Telhado de duas águas", "Telhado", "Telhado", "#b4533c", "area", "retângulo",
   "Arraste a área: o telhado se encaixa sozinho no topo das paredes/laje (G muda a direção)",
   acao="telhado", forma="duas", paleta=["roofs"])
_f("telhado1", "Telhado de uma água", "1 água", "Telhado", "#c4684c", "area", "retângulo",
   "Arraste a área: telhado de uma água, encaixado no topo da estrutura (G gira)",
   acao="telhado", forma="uma", paleta=["roofs"])
_f("pintar_parede", "Pintar paredes", "Pint.par.", "Pintura", "#c2674a", "pintar", "arrastar",
   "Clique ou arraste sobre as paredes para aplicar a textura e a cor escolhidas na paleta",
   alvo="walls", paleta=["walls"])
_f("pintar_piso", "Trocar piso", "Pint.piso", "Pintura", "#c9a06b", "pintar", "arrastar",
   "Clique ou arraste sobre pisos/lajes para aplicar a textura e a cor da paleta",
   alvo="floors", paleta=["floors"])
_f("pintar_telhado", "Trocar telhado", "Pint.tel.", "Pintura", "#b4533c", "pintar", "arrastar",
   "Clique sobre o telhado para aplicar a textura e a cor da paleta", alvo="roofs", paleta=["roofs"])

# Móveis: cada item do catálogo (modo_construcao.py) vira uma ferramenta com preço
CATALOGO = mc.Catalog() if mc is not None else None
ITEM_CAT = {i.model_kind: i for i in CATALOGO if i.model_kind in CATALOG} if CATALOGO else {}
CUSTO_POR_KIND = {k: it.cost for k, it in ITEM_CAT.items()}
for _k, _c in CATALOG.items():
    _w, _d = _c["size"]
    _it = ITEM_CAT.get(_k)
    _cor = "#" + "".join(f"{int(v * 255):02x}" for v in mix(STYLE[_c["parts"][0][0]]["color"], "#ffffff", 0.0))
    _f(_k, _c["nome"] + (f"  (R$ {_it.cost})" if _it else ""), _c["curto"], _c["cat"], _cor, "peca",
       f"R$ {_it.cost}" if _it else f"{_w:g}x{_d:g}m",
       "Clique para colocar | G gira | a altura é a do plano de construção", kind=_k)

# Ordem das ferramentas no inventário: a ordem acima, agrupada por categoria
ORDEM_CAT = {c: [i for i, f in FERRAMENTAS.items() if f["cat"] == c] for c in CATEGORIAS}


def valores_da_visao(v):
    """Abas de cada visão do inventário."""
    if v == "cat" or mc is None:
        return list(CATEGORIAS)
    return list(mc.ROOMS) if v == "room" else list(mc.FUNCTIONS)


def rotulo_aba(v, valor):
    if v == "cat":
        return valor
    return mc.ROOM_LABELS[valor] if v == "room" else mc.FUNCTION_LABELS[valor]


def ids_da_aba():
    """Ferramentas que aparecem no inventário na visão/aba atual (por categoria, cômodo ou função)."""
    v = state["visao"]
    if v == "cat" or CATALOGO is None:
        return ORDEM_CAT[state["vis"]["cat"]]
    itens = CATALOGO.by_room[state["vis"]["room"]] if v == "room" else CATALOGO.by_function[state["vis"]["func"]]
    return [i.model_kind for i in itens if i.model_kind in FERRAMENTAS]


def ferramenta():
    return FERRAMENTAS[state["hotbar"][state["slot"]]]


# --------------------------------------------------------------------------
# Interface: barra de itens (hotbar), inventário, painéis de texto
# --------------------------------------------------------------------------
def vtk_renderer():
    """O vtkRenderer "de verdade" (nas versões novas do PyVista ele fica escondido)."""
    r = plotter.renderer
    if hasattr(r, "AddActor2D"):
        return r
    for nome in ("_renderer", "vtk_renderer", "renderer"):
        v = getattr(r, nome, None)
        if v is not None and hasattr(v, "AddActor2D"):
            return v
    try:
        return plotter.render_window.GetRenderers().GetFirstRenderer()
    except Exception:
        return None


UI_ATORES: list = []          # todos os atores 2D da interface (para esconder nas fotos)


def adicionar_ator_2d(ator):
    """Coloca um ator 2D (texto/forma) na cena, pelo caminho que o PyVista oferece."""
    UI_ATORES.append(ator)
    try:
        plotter.add_actor(ator, reset_camera=False, pickable=False, render=False)
        return
    except TypeError:
        plotter.add_actor(ator, reset_camera=False, pickable=False)
        return
    except Exception:
        pass
    vtk_renderer().AddActor2D(ator)


def _ator_poligonos(pontos, triangulos, cor, opac=1.0):
    """Ator 2D feito de triângulos (coordenadas em pixels, relativas à posição do ator)."""
    from vtkmodules.vtkCommonCore import vtkPoints
    from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
    from vtkmodules.vtkRenderingCore import vtkActor2D, vtkPolyDataMapper2D
    pts = vtkPoints()
    for x, y in pontos:
        pts.InsertNextPoint(x, y, 0.0)
    celulas = vtkCellArray()
    for a, b, c in triangulos:
        celulas.InsertNextCell(3)
        celulas.InsertCellPoint(a)
        celulas.InsertCellPoint(b)
        celulas.InsertCellPoint(c)
    poly = vtkPolyData()
    poly.SetPoints(pts)
    poly.SetPolys(celulas)
    mapper = vtkPolyDataMapper2D()
    mapper.SetInputData(poly)
    ator = vtkActor2D()
    ator.SetMapper(mapper)
    ator.GetProperty().SetColor(*cor)
    ator.GetProperty().SetOpacity(opac)
    adicionar_ator_2d(ator)
    return ator, pts, poly


class Retangulo2D:
    """Retângulo colorido (fundo de painel). Crie-o ANTES dos textos que ficam sobre ele."""

    def __init__(self, cor, opac):
        self.a, self.pts, self.poly = _ator_poligonos([(0, 0)] * 4, [(0, 1, 2), (0, 2, 3)], cor, opac)

    def set(self, x, y, w, h):
        for i, (px, py) in enumerate(((x, y), (x + w, y), (x + w, y + h), (x, y + h))):
            self.pts.SetPoint(i, px, py, 0.0)
        self.pts.Modified()
        self.poly.Modified()

    def mostrar(self, sim):
        self.a.SetVisibility(1 if sim else 0)


class Engrenagem:
    """Botão de engrenagem desenhado com triângulos (se a forma falhar, vira um botão de texto 'Menu')."""
    TAM = 38

    def __init__(self):
        self.texto = None
        try:
            self.fundo = Retangulo2D((0.05, 0.07, 0.10), 0.85)
            dentes, r_in, r_out = 8, 11.5, 16.0
            passo = 2 * math.pi / dentes
            pts = [(0.0, 0.0)]
            for i in range(dentes):
                for r, d in ((r_in, -0.30), (r_out, -0.17), (r_out, 0.17), (r_in, 0.30)):
                    a = i * passo + d * passo
                    pts.append((r * math.cos(a), r * math.sin(a)))
            n = len(pts) - 1
            self.corpo, _, _ = _ator_poligonos(pts, [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)],
                                               (0.92, 0.93, 0.96))
            furo = [(0.0, 0.0)] + [(5.5 * math.cos(2 * math.pi * k / 24), 5.5 * math.sin(2 * math.pi * k / 24))
                                   for k in range(24)]
            self.furo, _, _ = _ator_poligonos(furo, [(0, 1 + k, 1 + (k + 1) % 24) for k in range(24)],
                                              (0.05, 0.07, 0.10))
        except Exception as e:
            etapa(f"Engrenagem desenhada como texto ({e}).")
            self.fundo = self.corpo = self.furo = None
            self.texto = Rotulo(" Menu ", tam=14, h="left", v="bottom", opac=0.9, quadro=(0.5, 0.5, 0.5))

    def pos(self, x, y, tam=TAM):
        if self.texto is not None:
            self.texto.pos(x - 24, y + 4)
            return
        self.fundo.set(x, y, tam, tam)
        self.corpo.SetPosition(x + tam / 2, y + tam / 2)
        self.furo.SetPosition(x + tam / 2, y + tam / 2)

    def mostrar(self, sim):
        if self.texto is not None:
            self.texto.mostrar(sim)
            return
        for a in (self.fundo, ):
            a.mostrar(sim)
        self.corpo.SetVisibility(1 if sim else 0)
        self.furo.SetVisibility(1 if sim else 0)


class Rotulo:
    """Caixa de texto 2D com fundo, desenhada sobre a cena."""

    def __init__(self, texto="", tam=13, cor=(1, 1, 1), fundo=(0.08, 0.10, 0.14), opac=0.80,
                 h="left", v="bottom", quadro=None):
        self.a = vtkTextActor()
        self.texto, self.tam = texto, tam
        self.a.SetInput(texto)
        p = self.a.GetTextProperty()
        p.SetFontFamilyToCourier()
        p.SetFontSize(tam)
        p.SetColor(*cor)
        p.SetBackgroundColor(*fundo)
        p.SetBackgroundOpacity(opac)
        {"left": p.SetJustificationToLeft, "center": p.SetJustificationToCentered,
         "right": p.SetJustificationToRight}[h]()
        {"bottom": p.SetVerticalJustificationToBottom, "top": p.SetVerticalJustificationToTop,
         "center": p.SetVerticalJustificationToCentered}[v]()
        if quadro:
            p.SetFrame(1)
            p.SetFrameColor(*quadro)
            p.SetFrameWidth(2)
        adicionar_ator_2d(self.a)

    def set(self, texto):
        self.texto = texto
        self.a.SetInput(texto)

    def pos(self, x, y):
        self.a.SetPosition(x, y)

    def mostrar(self, sim):
        self.a.SetVisibility(1 if sim else 0)

    def estilo(self, fundo=None, cor=None, quadro=None, largura=2):
        p = self.a.GetTextProperty()
        if fundo is not None:
            p.SetBackgroundColor(*fundo)
        if cor is not None:
            p.SetColor(*cor)
        if quadro is not None:
            p.SetFrame(1)
            p.SetFrameColor(*quadro)
            p.SetFrameWidth(largura)

    def medida(self):
        s = [0.0, 0.0]
        if state["janela_pronta"]:
            try:
                self.a.GetSize(vtk_renderer(), s)
            except Exception:
                pass
        if s[0] < 1 or s[1] < 1:                     # estimativa se o VTK não informar
            linhas = self.texto.split("\n")
            s = [max(len(l) for l in linhas) * 0.62 * self.tam + 10, len(linhas) * 1.35 * self.tam + 10]
        return s


def _lum(cor):
    r, g, b = mix(cor, cor, 0)
    return 0.299 * r + 0.587 * g + 0.114 * b


def _cor_texto(cor):
    return (0.05, 0.05, 0.05) if _lum(cor) > 0.55 else (1.0, 1.0, 1.0)


# ---------------------------------------------------------------------------------------------
# Ícones dos itens (desenhados por código: uma "foto" em perspectiva isométrica de cada peça)
# ---------------------------------------------------------------------------------------------
ICONE_PX = 64          # tamanho gerado (px); na tela são mostrados em 44 (barra) e 56 (inventário)
ICO_HOT, ICO_INV = 44, 56
_FUNDO_ICONE = (28, 34, 46)


def _rgb_material(mat):
    """Cor (r, g, b) de um material do programa ('base|#hex') ou de um '#hex'."""
    if mat.startswith("#"):
        hx = mat
    else:
        base, _, cor = mat.partition("|")
        hx = cor or STYLE.get(base, {"color": "#aaaaaa"})["color"]
    if mat.startswith("vidro"):
        hx = "#9fd3f2"
    return tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))


def _tom(rgb, f):
    return tuple(int(max(0, min(255, v * f))) for v in rgb)


def _iso(x, y, z):
    """Projeção isométrica: a câmera está em +x, -y, +z (vê o topo, a face da frente e a da direita)."""
    return (x + y) * 0.7071, z * 0.8192 + (y - x) * 0.7071 * 0.5736


def _desenhar_iso(caixas, extras=()):
    """caixas: [(material, (x0,x1,y0,y1,z0,z1))]; extras: [([(x,y,z),...], (r,g,b))] desenhados por cima."""
    from PIL import Image, ImageDraw
    ss = 3
    S = ICONE_PX * ss
    pts = []
    for _, b in caixas:
        pts += [_iso(x, y, z) for x in b[:2] for y in b[2:4] for z in b[4:6]]
    for poly, _ in extras:
        pts += [_iso(*p) for p in poly]
    xs, ys = zip(*pts)
    esc = 0.82 * S / max(max(xs) - min(xs), max(ys) - min(ys), 1e-6)
    ox, oy = S / 2 - (min(xs) + max(xs)) / 2 * esc, S / 2 + (min(ys) + max(ys)) / 2 * esc

    def P(x, y, z):
        sx, sy = _iso(x, y, z)
        return ox + sx * esc, oy - sy * esc

    img = Image.new("RGB", (S, S), _FUNDO_ICONE)
    d = ImageDraw.Draw(img)

    def face(pontos, cor):
        d.polygon([P(*p) for p in pontos], fill=cor, outline=_tom(cor, 0.5))

    ordem = sorted(caixas, key=lambda mb: (mb[1][0] + mb[1][1]) / 2 - (mb[1][2] + mb[1][3]) / 2
                   + (mb[1][4] + mb[1][5]) / 2)
    for mat, (x0, x1, y0, y1, z0, z1) in ordem:
        base = _rgb_material(mat)
        face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], _tom(base, 1.08))     # topo
        face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], _tom(base, 0.82))     # frente
        face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], _tom(base, 0.62))     # lado
    for pontos, cor in extras:
        face(pontos, cor)
    img = img.resize((ICONE_PX, ICONE_PX), Image.LANCZOS)
    return np.asarray(img.convert("RGBA"), dtype=np.uint8).copy()


def _icone_2d(desenho):
    from PIL import Image, ImageDraw
    ss = 3
    S = ICONE_PX * ss
    img = Image.new("RGB", (S, S), _FUNDO_ICONE)
    desenho(ImageDraw.Draw(img), S)
    img = img.resize((ICONE_PX, ICONE_PX), Image.LANCZOS)
    return np.asarray(img.convert("RGBA"), dtype=np.uint8).copy()


def _desenho_mao(d, S):                          # cursor em seta
    pts = [(0.30, 0.15), (0.30, 0.80), (0.46, 0.65), (0.58, 0.88), (0.68, 0.83), (0.56, 0.61), (0.78, 0.61)]
    d.polygon([(x * S, y * S) for x, y in pts], fill=(245, 245, 250), outline=(10, 10, 14), width=S // 40)


def _desenho_demolir(d, S):                      # parede de tijolo com um X vermelho
    for r in range(4):
        for c in range(3):
            x0 = (0.12 + c * 0.26 + (0.13 if r % 2 else 0)) * S
            y0 = (0.22 + r * 0.14) * S
            d.rectangle([x0, y0, x0 + 0.24 * S, y0 + 0.12 * S], fill=(150, 80, 62), outline=(70, 40, 34))
    w = S // 11
    d.line([(0.18 * S, 0.18 * S), (0.82 * S, 0.82 * S)], fill=(235, 50, 50), width=w)
    d.line([(0.82 * S, 0.18 * S), (0.18 * S, 0.82 * S)], fill=(235, 50, 50), width=w)


def _parede_icone(var, mat="parede", L=4.0, A=2.6):
    e = 0.3
    if var == "muro":
        return [(mat, (0, L, 0, e, 0, 1.0))], []
    if var == "guarda":
        return [("vidro", (0, L, 0.05, 0.12, 0, 1.0)), ("preto", (0, 0.14, 0, 0.2, 0, 1.08)),
                ("preto", (L - 0.14, L, 0, 0.2, 0, 1.08))], []
    if var == "lisa":
        return [(mat, (0, L, 0, e, 0, A))], []
    base = [(mat, (0, 1.2, 0, e, 0, A)), (mat, (2.8, L, 0, e, 0, A))]
    if var == "janela":
        return base + [(mat, (1.2, 2.8, 0, e, 0, 0.9)), (mat, (1.2, 2.8, 0, e, 2.0, A)),
                       ("vidro", (1.2, 2.8, 0.1, 0.2, 0.9, 2.0))], []
    if var == "vao":
        return base + [(mat, (1.2, 2.8, 0, e, 2.1, A))], []
    return base + [(mat, (1.2, 2.8, 0, e, 2.1, A)), ("porta", (1.3, 2.7, 0.08, 0.2, 0, 2.1))], []   # porta


def _telhado_icone(forma):
    t = _tom((180, 83, 60), 1.0)
    base = [("parede", (0.2, 3.8, 0.2, 3.8, -1.4, 0))]
    if forma == "uma":
        return base, [([(-0.4, -0.4, -0.3), (4.4, -0.4, -0.3), (4.4, 4.4, 1.5), (-0.4, 4.4, 1.5)], t),
                      ([(4.4, -0.4, -0.3), (4.4, 4.4, -0.3), (4.4, 4.4, 1.5)], (150, 145, 135))]
    return base, [([(-0.4, 4.4, -0.3), (4.4, 4.4, -0.3), (4.4, 2.0, 1.7), (-0.4, 2.0, 1.7)], _tom(t, 0.78)),
                  ([(-0.4, -0.4, -0.3), (4.4, -0.4, -0.3), (4.4, 2.0, 1.7), (-0.4, 2.0, 1.7)], _tom(t, 1.08)),
                  ([(4.4, -0.4, -0.3), (4.4, 4.4, -0.3), (4.4, 2.0, 1.7)], (150, 145, 135))]


def _rolo_icone(cor):                            # rolo de pintura
    return [(cor, (0.2, 3.4, 0, 0.9, 2.2, 3.1)), ("preto", (1.7, 1.9, 0.3, 0.5, 0.2, 2.2)),
            ("preto", (1.45, 2.15, 0.2, 0.6, 0.0, 0.3))], []


def gerar_icone(id_):
    """Imagem RGBA (ICONE_PX x ICONE_PX) do item, ou None se não for possível desenhá-la."""
    f = FERRAMENTAS[id_]
    try:
        if id_ == "mao":
            return _icone_2d(_desenho_mao)
        if id_ == "demolir":
            return _icone_2d(_desenho_demolir)
        if f["modo"] == "peca":
            return _desenhar_iso(list(CATALOG[f["kind"]]["parts"]))
        if id_ == "comodo":
            return _desenhar_iso([("piso", (0, 4, 0, 4, -0.2, 0)), ("parede", (0, 4, 3.7, 4, 0, 1.8)),
                                  ("parede", (0, 0.3, 0, 3.7, 0, 1.8))])
        if f["modo"] in ("linha", "anexo"):
            var = f.get("var", "lisa")
            caixas, extras = _parede_icone(var)
            if id_ == "fechar":
                caixas = caixas + [("#d9d2c0", (1.2, 2.8, -0.04, 0.0, 0.9, 2.0))]
            return _desenhar_iso(caixas, extras)
        if f["modo"] == "pintar":
            return _desenhar_iso(*_rolo_icone(f["cor"]))
        acao = f.get("acao")
        if acao == "telhado":
            return _desenhar_iso(*_telhado_icone(f["forma"]))
        if acao == "piso":
            mat = {"concreto": "concreto", "calcada": "calcada", "agua": "agua"}.get(f.get("mat"), "piso")
            if mat == "agua":
                anel = [("concreto", b) for b in ((0, 4, 0, 0.5, -0.3, 0.2), (0, 4, 3.5, 4, -0.3, 0.2),
                                                  (0, 0.5, 0.5, 3.5, -0.3, 0.2), (3.5, 4, 0.5, 3.5, -0.3, 0.2))]
                return _desenhar_iso(anel + [("agua", (0.5, 3.5, 0.5, 3.5, -0.3, 0.05))])
            if mat == "concreto":
                return _desenhar_iso([(mat, (0, 4, 0, 4, -0.7, 0))])
            gap = 0.08
            quad = [(mat, (x0 + gap, x0 + 2 - gap, y0 + gap, y0 + 2 - gap, -0.3, 0))
                    for x0 in (0, 2) for y0 in (0, 2)]
            return _desenhar_iso(quad)
    except Exception as e:
        etapa(f"(aviso) ícone de '{id_}' não pôde ser desenhado: {e}")
    return None


def textura_vtk(rgba):
    """Textura do VTK a partir de uma imagem RGBA do numpy (linha 0 = topo)."""
    from vtkmodules.util.numpy_support import numpy_to_vtk
    from vtkmodules.vtkCommonDataModel import vtkImageData
    from vtkmodules.vtkRenderingCore import vtkTexture
    h, w = rgba.shape[:2]
    img = vtkImageData()
    img.SetDimensions(w, h, 1)
    dados = numpy_to_vtk(np.ascontiguousarray(rgba[::-1]).reshape(-1, 4), deep=True)
    dados.SetName("icone")
    img.GetPointData().SetScalars(dados)
    tex = vtkTexture()
    tex.SetInputData(img)
    tex.InterpolateOn()
    return tex


class Icone2D:
    """Imagem quadrada na tela (um ícone). A textura pode ser trocada depois."""

    def __init__(self, tex):
        from vtkmodules.vtkCommonCore import vtkFloatArray, vtkPoints
        from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
        from vtkmodules.vtkRenderingCore import vtkPolyDataMapper2D, vtkTexturedActor2D
        self.pts = vtkPoints()
        for _ in range(4):
            self.pts.InsertNextPoint(0.0, 0.0, 0.0)
        celulas = vtkCellArray()
        for tri in ((0, 1, 2), (0, 2, 3)):
            celulas.InsertNextCell(3)
            for k in tri:
                celulas.InsertCellPoint(k)
        tc = vtkFloatArray()
        tc.SetNumberOfComponents(2)
        tc.SetName("TCoords")
        for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
            tc.InsertNextTuple2(u, v)
        self.poly = vtkPolyData()
        self.poly.SetPoints(self.pts)
        self.poly.SetPolys(celulas)
        self.poly.GetPointData().SetTCoords(tc)
        mapper = vtkPolyDataMapper2D()
        mapper.SetInputData(self.poly)
        self.a = vtkTexturedActor2D()
        self.a.SetMapper(mapper)
        self.a.SetTexture(tex)
        adicionar_ator_2d(self.a)

    def set_textura(self, tex):
        self.a.SetTexture(tex)

    def pos(self, x, y, tam):
        for i, (px, py) in enumerate(((x, y), (x + tam, y), (x + tam, y + tam), (x, y + tam))):
            self.pts.SetPoint(i, px, py, 0.0)
        self.pts.Modified()
        self.poly.Modified()

    def mostrar(self, sim):
        self.a.SetVisibility(1 if sim else 0)


ICONE_TEX = {}         # id da ferramenta -> textura do VTK (vazio se os ícones não puderam ser criados)


def preparar_icones():
    try:
        for id_ in FERRAMENTAS:
            img = gerar_icone(id_)
            if img is not None:
                ICONE_TEX[id_] = textura_vtk(img)
    except Exception as e:
        ICONE_TEX.clear()
        etapa(f"(aviso) ícones desativados: {e}")
    etapa(f"Ícones prontos: {len(ICONE_TEX)} de {len(FERRAMENTAS)}")


UI = dict(icones={}, hot_ico=[], modo_btn=None, andar_mais=None, andar_nome=None, andar_menos=None, hud=None, dica=None, titulo_inv=None, hot=[], visoes={}, tabs={}, slots={}, paleta={},
          engrenagem=None, menu_fundo=None, menu_titulo=None, menu_fechar=None, menu_abas={},
          menu_btns=[], menu_txts=[], menu_acoes=[], rects=[], win=None)

COMANDOS = (
    "CÂMERA\n"
    "  W A S D mover | Espaço sobe | Ctrl desce (R e F também) | Shift mais rápido\n"
    "  Botão direito + mouse: olhar | Scroll: avançar/recuar | Tab: câmera órbita\n"
    "MODOS\n"
    "  B alterna: CONSTRUÇÃO (mostra a grade, dá para editar) | VISUALIZAÇÃO (só olhar)\n"
    "  Y mostra/esconde os telhados ao construir\n"
    "CONSTRUIR\n"
    "  PgUp/PgDn ou setas Cima/Baixo: sobe/desce o andar (o de cima some, como no The Sims)\n"
    "  1-9 barra de itens | E inventário | [ ] ajuste fino da altura dentro do andar\n"
    "  G girar (item a colocar, móvel ou telhado selecionado) | Delete apagar | Z desfazer\n"
    "  Esc volta para a Mão (depois abre este menu)\n"
    "ATALHOS\n"
    "  C corte (, . move o corte) | O portas | F1-F5 vistas | P tour | F12 fotos\n"
    "  N hora | T sol anda | H sombras | K esta lista | F5/F9 salvar/carregar\n"
    "  F6 terreno vazio | F7 casa modelo"
)
MENU_ABAS = [("ambiente", "Ambiente"), ("camera", "Câmera e corte"), ("projeto", "Projeto"),
             ("comandos", "Comandos")]
LARG_PALETA = 262                      # largura da coluna da paleta (px)
CINZA_ESCURO, CINZA_ATIVO = (0.12, 0.15, 0.2), (0.85, 0.85, 0.9)
AMARELO = (1.0, 0.85, 0.1)


def _tentar(fn):
    try:
        return fn()
    except Exception as e:
        etapa(f"(aviso) elemento visual ignorado: {e}")
        return None


def criar_ui():
    # os fundos são criados primeiro: os atores 2D são desenhados na ordem de criação
    UI["menu_fundo"] = _tentar(lambda: Retangulo2D((0.04, 0.06, 0.09), 0.9))
    UI["engrenagem"] = Engrenagem()
    UI["modo_btn"] = Rotulo(" MODO: VISUALIZAR (B) ", tam=13, h="left", v="bottom", opac=1.0,
                            quadro=(0.8, 0.8, 0.8))
    UI["andar_mais"] = Rotulo(" Subir andar (PgUp) ", tam=13, h="left", v="bottom", opac=0.95,
                              quadro=(0.4, 0.4, 0.4))
    UI["andar_nome"] = Rotulo(" ANDAR: Térreo ", tam=14, h="left", v="bottom", fundo=(0.05, 0.07, 0.10),
                              opac=0.9, quadro=AMARELO)
    UI["andar_menos"] = Rotulo(" Descer andar (PgDn) ", tam=13, h="left", v="bottom", opac=0.95,
                               quadro=(0.4, 0.4, 0.4))
    UI["hud"] = Rotulo("", tam=14, h="center", v="top", fundo=(0.05, 0.07, 0.10), opac=0.85)
    UI["dica"] = Rotulo("", tam=14, h="center", v="bottom", fundo=(0.05, 0.07, 0.10), opac=0.85)
    UI["titulo_inv"] = Rotulo("INVENTÁRIO  -  clique num item para colocá-lo no slot selecionado "
                              "da barra (E ou Esc fecha)", tam=13, h="left", v="bottom",
                              fundo=(0.05, 0.07, 0.10), opac=0.9)
    UI["hot"] = [Rotulo("", tam=14, h="left", v="bottom", opac=0.9, quadro=(0.2, 0.2, 0.2))
                 for _ in range(9)]
    visoes = [("cat", "Categoria")] + ([("room", "Cômodo"), ("func", "Função")] if CATALOGO else [])
    for v, nome in visoes:
        UI["visoes"][v] = Rotulo(f" Ver por: {nome} ", tam=13, h="left", v="bottom", opac=0.95)
        for valor in valores_da_visao(v):
            UI["tabs"][(v, valor)] = Rotulo(f" {rotulo_aba(v, valor)} ", tam=13, h="left",
                                            v="bottom", opac=0.9)
    for id_, f in FERRAMENTAS.items():
        UI["slots"][id_] = Rotulo(f"{f['curto']:^9}\n{f['info']:^9}", tam=14, h="left",
                                  v="bottom", opac=0.95, quadro=(0.2, 0.2, 0.2))
    preparar_icones()                                        # figurinhas dos itens (inventário e barra)
    if ICONE_TEX:
        for id_ in FERRAMENTAS:
            if id_ in ICONE_TEX:
                UI["icones"][id_] = _tentar(lambda i=id_: Icone2D(ICONE_TEX[i]))
        UI["hot_ico"] = [ic for ic in (_tentar(lambda i=i: Icone2D(ICONE_TEX[state["hotbar"][i]]
                                                                   if state["hotbar"][i] in ICONE_TEX
                                                                   else next(iter(ICONE_TEX.values()))))
                                       for i in range(9)) if ic is not None]
        if len(UI["hot_ico"]) != 9:
            UI["hot_ico"] = []
    if mc is not None:                                       # blocos da paleta de cores
        nomes = {"walls": "Paredes", "floors": "Pisos", "roofs": "Telhados"}
        for cat, nome in nomes.items():
            ntex = len(mc.MATERIALS[cat])
            ncor = max(len(mc.iter_colors(cat, t)) for t in mc.MATERIALS[cat])
            UI["paleta"][cat] = dict(
                nome=nome,
                titulo=Rotulo(f" Paleta: {nome} ", tam=13, h="left", v="bottom",
                              fundo=(0.05, 0.07, 0.10), opac=0.9),
                tex=[Rotulo("", tam=13, h="left", v="bottom", opac=0.95) for _ in range(ntex)],
                cor=[Rotulo("    ", tam=13, h="left", v="bottom", opac=1.0, quadro=(0.15, 0.15, 0.15))
                     for _ in range(ncor)])
    # menu de configurações (engrenagem)
    UI["menu_titulo"] = Rotulo(" CONFIGURAÇÕES ", tam=15, h="left", v="bottom", fundo=(0.2, 0.25, 0.35),
                               opac=1.0)
    UI["menu_fechar"] = Rotulo(" Fechar (Esc) ", tam=13, h="left", v="bottom", fundo=(0.5, 0.15, 0.15),
                               opac=1.0, quadro=(0.8, 0.4, 0.4))
    for aba_id, nome in MENU_ABAS:
        UI["menu_abas"][aba_id] = Rotulo(f" {nome} ", tam=13, h="left", v="bottom", opac=0.95)
    UI["menu_btns"] = [Rotulo("", tam=13, h="left", v="bottom", opac=0.95, quadro=(0.3, 0.3, 0.3))
                       for _ in range(24)]
    UI["menu_txts"] = [Rotulo("", tam=13, h="left", v="bottom", opac=0.0) for _ in range(8)]
    atualizar_ui()


def atualizar_paleta():
    """Marca a textura e a cor escolhidas e mostra as cores da textura atual."""
    if mc is None:
        return
    for cat, bloco in UI["paleta"].items():
        tex_sel, cor_sel = state["estilo"][cat]
        for rot, t in zip(bloco["tex"], mc.MATERIALS[cat]):
            ativa = t == tex_sel
            rot.set(f" {mc.TEXTURE_LABELS[t]} ")
            rot.estilo(fundo=CINZA_ATIVO if ativa else CINZA_ESCURO,
                       cor=(0.05, 0.05, 0.05) if ativa else (1, 1, 1),
                       quadro=AMARELO if ativa else (0.3, 0.3, 0.3))
        for rot, (cid, hx) in zip(bloco["cor"], mc.iter_colors(cat, tex_sel)):
            ativa = cid == cor_sel
            rot.estilo(fundo=mix(hx, hx, 0), quadro=AMARELO if ativa else (0.15, 0.15, 0.15),
                       largura=4 if ativa else 1)


def atualizar_ui():
    """Atualiza textos e cores da barra de itens, do inventário e da paleta."""
    for i, rot in enumerate(UI["hot"]):
        f = FERRAMENTAS[state["hotbar"][i]]
        rot.set(f"{i + 1:^9}\n{f['curto']:^9}")
        sel = i == state["slot"]
        rot.estilo(fundo=mix(f["cor"], f["cor"], 0), cor=_cor_texto(f["cor"]),
                   quadro=AMARELO if sel else (0.15, 0.15, 0.15), largura=5 if sel else 2)
    for i, ico in enumerate(UI["hot_ico"]):
        tex = ICONE_TEX.get(state["hotbar"][i])
        if tex is not None:
            ico.set_textura(tex)
    for id_, rot in UI["slots"].items():
        f = FERRAMENTAS[id_]
        atual = id_ == state["hotbar"][state["slot"]]
        rot.estilo(fundo=mix(f["cor"], f["cor"], 0), cor=_cor_texto(f["cor"]),
                   quadro=AMARELO if atual else (0.15, 0.15, 0.15), largura=5 if atual else 2)
    for v, rot in UI["visoes"].items():
        ativa = v == state["visao"]
        rot.estilo(fundo=(0.95, 0.8, 0.3) if ativa else CINZA_ESCURO,
                   cor=(0.05, 0.05, 0.05) if ativa else (1, 1, 1),
                   quadro=AMARELO if ativa else (0.3, 0.3, 0.3))
    for (v, valor), rot in UI["tabs"].items():
        ativa = valor == state["vis"][v]
        rot.estilo(fundo=CINZA_ATIVO if ativa else CINZA_ESCURO,
                   cor=(0.05, 0.05, 0.05) if ativa else (1, 1, 1),
                   quadro=AMARELO if ativa else (0.3, 0.3, 0.3))
    for aba_id, rot in UI["menu_abas"].items():
        ativa = aba_id == state["menu_aba"]
        rot.estilo(fundo=CINZA_ATIVO if ativa else CINZA_ESCURO,
                   cor=(0.05, 0.05, 0.05) if ativa else (1, 1, 1),
                   quadro=AMARELO if ativa else (0.3, 0.3, 0.3))
    atualizar_paleta()
    atualizar_ui_dica()
    hud()


def _bloco_paleta(cat, x0, y_top):
    """Posiciona um bloco da paleta (título, texturas, cores) e devolve o y logo abaixo dele."""
    bloco = UI["paleta"][cat]
    tw, th = bloco["titulo"].medida()
    bloco["titulo"].pos(x0, y_top - th)
    bloco["titulo"].mostrar(True)
    y = y_top - th - 4
    x = x0
    texturas = list(mc.MATERIALS[cat])
    for rot, t in zip(bloco["tex"], texturas):
        w_, h_ = rot.medida()
        if x + w_ > x0 + LARG_PALETA and x > x0:
            x, y = x0, y - h_ - 4
        rot.pos(x, y - h_)
        rot.mostrar(True)
        UI["rects"].append((x, y - h_, x + w_, y, "tex", (cat, t)))
        x += w_ + 4
    y -= h_ + 8
    tex_sel = state["estilo"][cat][0]
    sw, sh = bloco["cor"][0].medida()
    x = x0
    for n, (rot, (cid, _)) in enumerate(zip(bloco["cor"], mc.iter_colors(cat, tex_sel))):
        if n and n % 6 == 0:
            x, y = x0, y - sh - 4
        rot.pos(x, y - sh)
        rot.mostrar(True)
        UI["rects"].append((x, y - sh, x + sw, y, "cor", (cat, cid)))
        x += sw + 4
    return y - sh - 14


# ---- menu de configurações (a engrenagem) ----------------------------------------------
def _fechando(fn):
    """Ação de botão que primeiro fecha o menu (para ver o resultado na cena)."""
    def agir():
        alternar_menu(False)
        fn()
    return agir


def definir_hora(h):
    state["hora"] = h % 24
    atualizar_ceu()
    plotter.render()


def definir_camera(modo):
    if cam["mode"] != modo:
        trocar_camera()


def conteudo_menu(aba):
    """Linhas do menu: ("t", texto) = título/texto; ("b", [(rótulo, ação, ativo), ...]) = linha de botões."""
    h = state["hora"] % 24
    if aba == "ambiente":
        return [
            ("t", "SOMBRAS   (com elas ligadas, vidro e água ficam opacos)"),
            ("b", [(f"Sombras: {'ligadas' if state['sombras'] else 'desligadas'}", alternar_sombras,
                    state["sombras"])]),
            ("t", f"HORÁRIO  -  agora {int(h):02d}:{int((h % 1) * 60):02d}"),
            ("b", [("Manhã", lambda: definir_hora(8.0), False),
                   ("Meio-dia", lambda: definir_hora(12.0), False),
                   ("Fim de tarde", lambda: definir_hora(17.5), False),
                   ("Noite", lambda: definir_hora(22.0), False)]),
            ("b", [("- 1 hora", lambda: definir_hora(state["hora"] - 1), False),
                   ("+ 1 hora", lambda: definir_hora(state["hora"] + 1), False),
                   (f"Sol andando sozinho: {'sim' if state['ciclo'] else 'não'}", alternar_ciclo,
                    state["ciclo"])]),
            ("t", "PORTAS"),
            ("b", [(f"Portas: {'abertas' if state['portas'] else 'fechadas'} (clique para alternar)",
                    abrir_portas, state["portas"])]),
        ]
    if aba == "camera":
        return [
            ("t", "CÂMERA"),
            ("b", [("Livre (voar)", lambda: definir_camera("voar"), cam["mode"] == "voar"),
                   ("Órbita (girar em volta)", lambda: definir_camera("orbita"), cam["mode"] == "orbita")]),
            ("t", "CORTE"),
            ("b", [(nome[0].upper() + nome[1:], (lambda i=i: definir_corte(i)), CUT["i"] == i)
                   for i, (nome, _) in enumerate(CUT_MODES)]),
            ("b", [("Mover corte -", lambda: mover_corte(-0.5), False),
                   ("Mover corte +", lambda: mover_corte(0.5), False)]),
            ("t", "VISTAS PRONTAS E APRESENTAÇÃO"),
            ("b", [(VISTAS[v]["titulo"].split(" (")[0], _fechando(lambda v=v: ir_para_vista(v)), False)
                   for v in ("fachada", "corte_lateral", "planta_terreo", "planta_superior", "aerea")]),
            ("b", [("Tour automático", _fechando(iniciar_tour), False),
                   ("Salvar fotos do relatório", _fechando(gerar_relatorio), False)]),
        ]
    if aba == "projeto":
        resumo = [f"Peças na casa: {len(PLACED)}     Plano de construção: {state['z']:.2f} m "
                  f"(andar {state['z'] / ALT_ANDAR:.2f})"]
        if CATALOGO is not None:
            compras = [it["spec"]["kind"] for it in PLACED
                       if it["spec"]["tipo"] == "movel" and it["spec"]["kind"] in CUSTO_POR_KIND]
            total = sum(CUSTO_POR_KIND[k] for k in compras)
            resumo.append(f"Móveis comprados: {len(compras)}     Custo total: R$ {total:,}".replace(",", "."))
        return [
            ("t", "MODO"),
            ("b", [("Construção", lambda: definir_modo("construir"), state["modo"] == "construir"),
                   ("Visualização (só olhar)", lambda: definir_modo("visualizar"), state["modo"] == "visualizar"),
                   (f"Telhado ao construir: {'visível' if state['mostrar_telhado'] else 'oculto'}",
                    alternar_telhado, state["mostrar_telhado"])]),
            ("t", "\n".join(resumo)),
            ("b", [("Salvar projeto", salvar, False), ("Carregar projeto", carregar, False)]),
            ("b", [("Terreno vazio", terreno_vazio, False), ("Casa modelo", casa_modelo, False)]),
        ]
    return [("t", COMANDOS)]


def _layout_menu(w, h):
    for rot in ([UI["menu_titulo"], UI["menu_fechar"]] + list(UI["menu_abas"].values())
                + UI["menu_btns"] + UI["menu_txts"]):
        rot.mostrar(False)
    if UI["menu_fundo"] is not None:
        UI["menu_fundo"].mostrar(False)
    UI["menu_acoes"] = []
    if not state["menu"]:
        return
    larg = min(780, w - 40)
    x0, topo = (w - larg) / 2, h - 70
    y = topo
    tw, th = UI["menu_titulo"].medida()
    UI["menu_titulo"].pos(x0, y - th)
    UI["menu_titulo"].mostrar(True)
    fw, fh = UI["menu_fechar"].medida()
    UI["menu_fechar"].pos(x0 + larg - fw, y - fh)
    UI["menu_fechar"].mostrar(True)
    UI["rects"].append((x0 + larg - fw, y - fh, x0 + larg, y, "menu", None))
    y -= th + 10
    xt = x0
    ah = 0
    for aba_id, _ in MENU_ABAS:
        rot = UI["menu_abas"][aba_id]
        aw, ah = rot.medida()
        rot.pos(xt, y - ah)
        rot.mostrar(True)
        UI["rects"].append((xt, y - ah, xt + aw, y, "maba", aba_id))
        xt += aw + 6
    y -= ah + 14
    ib = it = 0
    for linha in conteudo_menu(state["menu_aba"]):
        if linha[0] == "t":
            if it >= len(UI["menu_txts"]):
                continue
            rot = UI["menu_txts"][it]
            it += 1
            rot.set(linha[1])
            _, th_ = rot.medida()
            rot.pos(x0, y - th_)
            rot.mostrar(True)
            y -= th_ + 8
            continue
        x, alt_linha = x0, 0
        for rotulo, acao, ativo in linha[1]:
            if ib >= len(UI["menu_btns"]):
                break
            rot = UI["menu_btns"][ib]
            ib += 1
            rot.set(f" {rotulo} ")
            bw, bh = rot.medida()
            if x + bw > x0 + larg and x > x0:                     # quebra de linha
                x, y, alt_linha = x0, y - alt_linha - 6, 0
            rot.estilo(fundo=CINZA_ATIVO if ativo else CINZA_ESCURO,
                       cor=(0.05, 0.05, 0.05) if ativo else (1, 1, 1),
                       quadro=AMARELO if ativo else (0.3, 0.3, 0.3))
            rot.pos(x, y - bh)
            rot.mostrar(True)
            UI["menu_acoes"].append(acao)
            UI["rects"].append((x, y - bh, x + bw, y, "mbtn", len(UI["menu_acoes"]) - 1))
            x += bw + 6
            alt_linha = max(alt_linha, bh)
        y -= alt_linha + 12
    if UI["menu_fundo"] is not None:
        UI["menu_fundo"].set(x0 - 14, y - 6, larg + 28, (topo + 8) - (y - 6))
        UI["menu_fundo"].mostrar(True)


def layout_ui():
    """Posiciona os painéis de acordo com o tamanho atual da janela."""
    w, h = plotter.window_size
    UI["win"] = (w, h)
    UI["rects"] = []
    UI["hud"].pos(w / 2, h - 16)                            # aviso curto no topo (some sozinho)
    UI["hud"].mostrar(bool(state["msg"]))
    gt = Engrenagem.TAM                                      # engrenagem no canto superior direito
    gx, gy = w - gt - 12, h - gt - 12
    UI["engrenagem"].pos(gx, gy, gt)
    UI["engrenagem"].mostrar(True)
    UI["rects"].append((gx, gy, gx + gt, gy + gt, "menu", None))
    construindo = state["modo"] == "construir"
    # botão do modo (construir / visualizar), ao lado da engrenagem
    mrot = UI["modo_btn"]
    mrot.set(" MODO: CONSTRUIR (B) " if construindo else " MODO: VISUALIZAR (B) ")
    mrot.estilo(fundo=(0.95, 0.75, 0.2) if construindo else (0.2, 0.45, 0.7),
                cor=(0.05, 0.05, 0.05) if construindo else (1, 1, 1))
    mw, mh = mrot.medida()
    mx, my = gx - mw - 8, gy + (gt - mh) / 2
    mrot.pos(mx, my)
    mrot.mostrar(True)
    UI["rects"].append((mx, my, mx + mw, my + mh, "modo", None))
    # controle de andar (só ao construir): como as setinhas de andar do The Sims
    for chave in ("andar_mais", "andar_nome", "andar_menos"):
        UI[chave].mostrar(False)
    if construindo and not state["menu"]:
        UI["andar_nome"].set(f" ANDAR: {nome_do_andar(state['nivel'])} ")
        UI["andar_mais"].estilo(fundo=CINZA_ESCURO if state["nivel"] < NIVEL_MAX else (0.25, 0.25, 0.25),
                                cor=(1, 1, 1) if state["nivel"] < NIVEL_MAX else (0.6, 0.6, 0.6))
        UI["andar_menos"].estilo(fundo=CINZA_ESCURO if state["nivel"] > 0 else (0.25, 0.25, 0.25),
                                 cor=(1, 1, 1) if state["nivel"] > 0 else (0.6, 0.6, 0.6))
        y_cursor = gy - 12
        for chave, delta in (("andar_mais", +1), ("andar_nome", 0), ("andar_menos", -1)):
            rot = UI[chave]
            rw, rh = rot.medida()
            rx, ry = w - 12 - rw, y_cursor - rh
            rot.pos(rx, ry)
            rot.mostrar(True)
            if delta:
                UI["rects"].append((rx, ry, rx + rw, ry + rh, "nivel", delta))
            y_cursor = ry - 4
    # barra de itens (só ao construir)
    sw, sh = UI["hot"][0].medida()
    ico = ICO_HOT if UI["hot_ico"] else 0
    cw, extra = max(sw, ico), (ico + 2 if ico else 0)
    gap = 6
    x0 = (w - (9 * cw + 8 * gap)) / 2
    for i, rot in enumerate(UI["hot"]):
        x = x0 + i * (cw + gap)
        rot.pos(x + (cw - sw) / 2, 12)
        rot.mostrar(construindo)
        if ico:
            UI["hot_ico"][i].pos(x + (cw - ico) / 2, 12 + sh + 2, ico)
            UI["hot_ico"][i].mostrar(construindo)
        if construindo:
            UI["rects"].append((x, 12, x + cw, 12 + sh + extra, "hot", i))
    UI["dica"].pos(w / 2, 12 + sh + extra + 8)
    UI["dica"].mostrar(state["dica_ate"] > time.perf_counter() and not state["menu"] and construindo)
    # paleta de cores (só aparece quando a ferramenta usa texturas e nada está aberto)
    for bloco in UI["paleta"].values():
        bloco["titulo"].mostrar(False)
        for rot in bloco["tex"] + bloco["cor"]:
            rot.mostrar(False)
    if mc is not None and not state["inv"] and not state["menu"] and construindo:
        y = h * 0.78
        for cat in ferramenta().get("paleta", []):
            y = _bloco_paleta(cat, 10, y)
    # menu de configurações
    _layout_menu(w, h)
    # inventário
    for rot in (list(UI["slots"].values()) + list(UI["tabs"].values()) + list(UI["visoes"].values())
                + [ic for ic in UI["icones"].values() if ic is not None]):
        rot.mostrar(False)
    UI["titulo_inv"].mostrar(state["inv"])
    if not state["inv"]:
        return
    ids = ids_da_aba()
    tw0, th0 = UI["slots"][ids[0]].medida() if ids else (sw, sh)
    ico_i = ICO_INV if UI["icones"] else 0
    isw, ish = max(tw0, ico_i), th0 + (ico_i + 4 if ico_i else 0)       # espaço de cada item: ícone + nome
    cols = 8
    gx0 = (w - (cols * isw + (cols - 1) * gap)) / 2
    ytop = h * 0.64
    tab_h = UI["tabs"][("cat", CATEGORIAS[0])].medida()[1]
    xt = gx0                                                  # abas do valor de cada visão
    for valor in valores_da_visao(state["visao"]):
        rot = UI["tabs"][(state["visao"], valor)]
        tw, th = rot.medida()
        rot.pos(xt, ytop + 8)
        rot.mostrar(True)
        UI["rects"].append((xt, ytop + 8, xt + tw, ytop + 8 + th, "aba", (state["visao"], valor)))
        xt += tw + 4
    xv, yv = gx0, ytop + 8 + tab_h + 4                        # "Ver por: Categoria | Cômodo | Função"
    for v, rot in UI["visoes"].items():
        tw, th = rot.medida()
        rot.pos(xv, yv)
        rot.mostrar(True)
        UI["rects"].append((xv, yv, xv + tw, yv + th, "vis", v))
        xv += tw + 4
    UI["titulo_inv"].pos(gx0, yv + tab_h + 6)
    for n, id_ in enumerate(ids):                             # itens da aba
        r, c = divmod(n, cols)
        x, y = gx0 + c * (isw + gap), ytop - (r + 1) * (ish + gap)
        UI["slots"][id_].pos(x + (isw - tw0) / 2, y)
        UI["slots"][id_].mostrar(True)
        if UI["icones"].get(id_) is not None:
            UI["icones"][id_].pos(x + (isw - ico_i) / 2, y + th0 + 4, ico_i)
            UI["icones"][id_].mostrar(True)
        UI["rects"].append((x, y, x + isw, y + ish, "item", id_))


def _dica_do_retangulo(acao, arg):
    if acao == "hot":
        f = FERRAMENTAS[state["hotbar"][arg]]
        return f" {f['nome']}: {f['dica']} "
    if acao == "item":
        f = FERRAMENTAS[arg]
        return f" {f['nome']}: {f['dica']} "
    if acao == "tex":
        cat, t = arg
        return f" {mc.MATERIALS[cat][t]['label']} "
    if acao == "cor":
        cat, cid = arg
        tex = state["estilo"][cat][0]
        return f" {mc.MATERIALS[cat][tex]['label']} / {cid}  {mc.hex_for(cat, tex, cid)} "
    if acao == "menu":
        return " Menu: sombras, horário, corte, vistas, arquivos e lista de comandos "
    return None


def mostrar_dica(texto, seg=3.0):
    """Mostra a dica por alguns segundos (depois ela some, para deixar a tela limpa)."""
    UI["dica"].set(texto)
    state["dica_ate"] = time.perf_counter() + seg
    UI["dica"].mostrar(not state["menu"] and state["modo"] == "construir")


def ui_hover(x, y):
    """Mostra o nome (e o preço) do item, ou da textura/cor, sob o mouse."""
    for (x0, y0, x1, y1, acao, arg) in reversed(UI["rects"]):
        if x0 <= x <= x1 and y0 <= y <= y1:
            texto = _dica_do_retangulo(acao, arg)
            if texto:
                mostrar_dica(texto, 2.0)
                return True
    return False


def atualizar_ui_dica():
    f = ferramenta()
    mostrar_dica(f" {f['nome']}: {f['dica']} ", 3.0)


def ui_click(x, y):
    """Trata cliques na interface. Devolve True se o clique foi consumido."""
    for (x0, y0, x1, y1, acao, arg) in reversed(UI["rects"]):
        if x0 <= x <= x1 and y0 <= y <= y1:
            if acao == "hot":
                selecionar_slot(arg)
            elif acao == "menu":
                alternar_menu()
            elif acao == "modo":
                alternar_modo()
            elif acao == "nivel":
                definir_nivel(state["nivel"] + arg)
            elif acao == "maba":
                state["menu_aba"] = arg
                layout_ui()
                atualizar_ui()
            elif acao == "mbtn":
                UI["menu_acoes"][arg]()
                if state["menu"]:
                    layout_ui()                                # os rótulos podem ter mudado
            elif acao == "vis":
                state["visao"] = arg
                layout_ui()
                atualizar_ui()
            elif acao == "aba":
                state["vis"][arg[0]] = arg[1]
                layout_ui()
                atualizar_ui()
            elif acao == "item":
                state["hotbar"][state["slot"]] = arg
                nova_ferramenta()
            elif acao in ("tex", "cor"):
                cat, valor = arg
                tex_atual, cor_atual = state["estilo"][cat]
                if acao == "tex":
                    cores = [c for c, _ in mc.iter_colors(cat, valor)]
                    state["estilo"][cat] = (valor, cor_atual if cor_atual in cores else cores[0])
                else:
                    state["estilo"][cat] = (tex_atual, valor)
                state["previa_key"] = None
                layout_ui()
                atualizar_ui()
                atualizar_previa()
            plotter.render()
            return True
    return False


def alternar_menu(abrir=None, aba=None):
    """Abre/fecha o menu de configurações (a engrenagem)."""
    state["menu"] = (not state["menu"]) if abrir is None else abrir
    if aba:
        state["menu_aba"] = aba
    if state["menu"]:
        state["inv"] = False
    limpar_previa()
    layout_ui()
    atualizar_ui()
    atualizar_grade()
    plotter.render()


def ocultar_ui():
    """Esconde toda a interface (usado para tirar as fotos do relatório sem botões na imagem)."""
    for a in UI_ATORES:
        a.SetVisibility(0)


def restaurar_ui():
    layout_ui()
    hud()
    plotter.render()


def alternar_inventario(abrir=None):
    state["inv"] = (not state["inv"]) if abrir is None else abrir
    if state["inv"]:
        state["menu"] = False
    limpar_previa()
    layout_ui()
    atualizar_ui()
    atualizar_grade()                           # a grade some com o inventário e volta ao fechar
    plotter.render()


def nova_ferramenta():
    """Chamado quando a ferramenta ativa muda (troca de slot ou de item)."""
    state["ancora"] = None
    state["rot"] = 0
    limpar_previa()
    layout_ui()
    atualizar_ui()
    atualizar_grade()
    atualizar_previa()
    plotter.render()


def selecionar_slot(i):
    state["slot"] = i
    layout_ui()
    nova_ferramenta()


def hud():
    """Aviso curto no topo da tela. Some sozinho depois de alguns segundos (tela limpa)."""
    if UI["hud"] is None:
        return
    msg = state["msg"]
    if msg != state["msg_visto"]:
        state["msg_visto"] = msg
        state["msg_ate"] = time.perf_counter() + 4.0
    UI["hud"].set(f" {msg} " if msg else " ")
    UI["hud"].mostrar(bool(msg))


def aviso(txt):
    state["msg"] = txt
    hud()
    plotter.render()


# --------------------------------------------------------------------------
# Grade de construção e ponto sob o mouse
# --------------------------------------------------------------------------
_grade_base = pv.Plane(center=(0.5 * (LOTE[0] + LOTE[1]), 0.5 * (LOTE[2] + LOTE[3]), 0),
                       direction=(0, 0, 1), i_size=LOTE[1] - LOTE[0], j_size=LOTE[3] - LOTE[2],
                       i_resolution=int(LOTE[1] - LOTE[0]), j_resolution=int(LOTE[3] - LOTE[2]))


def atualizar_grade():
    """Desenha a grade no plano de construção do andar atual (só no modo construção)."""
    if state["modo"] == "construir" and not state["inv"] and not state["menu"]:
        g = _grade_base.translate((0, 0, state["z"] + 0.01), inplace=False)
        # linhas opacas: com as sombras ligadas o VTK não desenha objetos translúcidos
        plotter.add_mesh(g, name="grade", style="wireframe", color="#dfe6ee",
                         line_width=1, lighting=False, reset_camera=False, pickable=False)
    else:
        try:
            plotter.remove_actor("grade")
        except Exception:
            pass


def mudar_altura(delta):
    """Ajuste fino do plano DENTRO do andar (ex.: 0,95 m para pôr algo em cima de uma bancada)."""
    base = state["nivel"] * ALT_ANDAR
    novo = float(np.clip(state["z"] + delta, base, base + ALT_PAREDE))
    state["z"] = round(round(novo / 0.05) * 0.05, 3)
    state["previa_key"] = None
    aviso(f"Altura do plano: {state['z'] - base:+.2f} m acima do piso do andar")
    atualizar_grade()
    atualizar_previa()


def mouse_ray(x, y):
    """Raio (origem, direção unitária) que sai da câmera passando pelo pixel (x, y)."""
    w, h = plotter.window_size
    c = plotter.camera
    pos = np.array(c.position, float)
    f = np.array(c.focal_point, float) - pos
    f /= np.linalg.norm(f)
    r = np.cross(f, np.array(c.up, float))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    th = math.tan(math.radians(c.view_angle) / 2.0)          # meia-abertura vertical
    nx, ny = 2.0 * x / w - 1.0, 2.0 * y / h - 1.0
    d = f + r * (nx * th * w / h) + u * (ny * th)
    return pos, d / np.linalg.norm(d)


def ponto_plano(x, y, z):
    """Onde o raio do mouse cruza o plano horizontal na altura z."""
    p0, d = mouse_ray(x, y)
    if abs(d[2]) < 1e-9:
        return None
    t = (z - p0[2]) / d[2]
    if t <= 0:
        return None
    p = p0 + t * d
    if not (LOTE[0] - 3 <= p[0] <= LOTE[1] + 3 and LOTE[2] - 3 <= p[1] <= LOTE[3] + 3):
        return None
    return p


def ray_box(p0, d, b):
    tmin, tmax = 0.0, np.inf
    for i in range(3):
        lo, hi = b[2 * i], b[2 * i + 1]
        if abs(d[i]) < 1e-12:
            if p0[i] < lo or p0[i] > hi:
                return None
        else:
            t1, t2 = (lo - p0[i]) / d[i], (hi - p0[i]) / d[i]
            if t1 > t2:
                t1, t2 = t2, t1
            tmin, tmax = max(tmin, t1), min(tmax, t2)
            if tmin > tmax:
                return None
    return tmin


def pick_item(x, y, filtro=None):
    """Peça mais próxima sob o mouse (respeitando o corte)."""
    p0, d = mouse_ray(x, y)
    melhor, tmelhor = None, np.inf
    for it in PLACED:
        if (filtro is not None and not filtro(it)) or not item_visivel(it):
            continue
        for b in it["bounds"]:
            t = ray_box(p0, d, b)
            if t is None or t >= tmelhor or not ponto_visivel(p0 + t * d):
                continue
            melhor, tmelhor = it, t
    return melhor


# --------------------------------------------------------------------------
# Pré-visualização, destaque e seleção
# --------------------------------------------------------------------------
def contorno(item):
    ms = [m for _, m in item["meshes"]]
    malha = ms[0] if len(ms) == 1 else pv.merge(ms, merge_points=False).extract_surface()
    return malha.extract_feature_edges(feature_angle=30, boundary_edges=False,
                                       non_manifold_edges=False, manifold_edges=False)


def limpar_previa():
    state["previa_key"] = None
    for nome in ("fantasma", "fantasma_ruim"):
        try:
            plotter.remove_actor(nome)
        except Exception:
            pass
    mostrar_alvo(None, None)


def mostrar_previa(bons, ruins, chave):
    if chave == state["previa_key"]:
        return
    state["previa_key"] = chave
    for nome, itens, cor in (("fantasma", bons, "#46e08a"), ("fantasma_ruim", ruins, "#ff5a5a")):
        ms = [m for it in itens for _, m in it["meshes"]]
        if not ms:
            try:
                plotter.remove_actor(nome)
            except Exception:
                pass
            continue
        malha = ms[0] if len(ms) == 1 else pv.merge(ms, merge_points=False)
        # opaco e "aceso": translúcido sumiria com as sombras ligadas
        plotter.add_mesh(malha, name=nome, color=cor, ambient=0.55, diffuse=0.6, reset_camera=False,
                         pickable=False, smooth_shading=False)
    plotter.render()


def mostrar_alvo(item, cor):
    """Contorno colorido em volta da peça sob o mouse (ferramentas Janela, Porta, Demolir...)."""
    if item is state["alvo"] and cor == state["alvo_cor"]:
        return
    state["alvo"], state["alvo_cor"] = item, cor
    if item is None:
        try:
            plotter.remove_actor("alvo")
        except Exception:
            pass
    else:
        plotter.add_mesh(contorno(item), color=cor, line_width=5, name="alvo",
                         reset_camera=False, pickable=False)
    plotter.render()


def select(item):
    state["selected"] = item
    if item is None:
        try:
            plotter.remove_actor("selecao")
        except Exception:
            pass
        if state["msg"].startswith("Selecionado"):
            state["msg"] = ""
    else:
        plotter.add_mesh(contorno(item), color="#ffb300", line_width=4, name="selecao",
                         reset_camera=False, pickable=False)
        state["msg"] = f"Selecionado: {nome_item(item)}   (G gira, Delete apaga)"
    hud()
    plotter.render()


# --------------------------------------------------------------------------
# O que cada ferramenta cria
# --------------------------------------------------------------------------
def estilo_atual(cat):
    """Textura e cor (hex) escolhidas na paleta para 'walls' | 'floors' | 'roofs' ({} se não há paleta)."""
    if mc is None:
        return {}
    tex, cor_id = state["estilo"][cat]
    return dict(tex=tex, cor=mc.hex_for(cat, tex, cor_id))


def specs_linha(a, b, z, f):
    (gx, gy), (hx, hy) = a, b
    dx, dy = abs(hx - gx), abs(hy - gy)
    if dx == 0 and dy == 0:
        return []
    estilo = estilo_atual("walls")
    if dx >= dy:
        return [dict(tipo="parede", eixo="x", a=k, b=gy, z=z, var=f["var"], **estilo)
                for k in range(min(gx, hx), max(gx, hx))]
    return [dict(tipo="parede", eixo="y", a=k, b=gx, z=z, var=f["var"], **estilo)
            for k in range(min(gy, hy), max(gy, hy))]


def topo_da_estrutura(x0, x1, y0, y1, padrao, nivel_max=None):
    """
    Altura em que o beiral do telhado deve assentar, lida da própria estrutura (sem fórmula fixa):
      1. topo da parede mais alta dentro do retângulo (muros e guarda-corpos não contam);
      2. se há uma laje de cobertura no topo das paredes (ou acima), o beiral assenta nela;
      3. senão, topo das paredes + folga: a face de baixo do telhado desce TELHADO_K * ESP/2
         na face externa da parede e, sem a folga, "morderia" o topo dela.
    Sem paredes no retângulo, usa o plano de construção (padrao).
    nivel_max: só considera o que está nesse andar ou abaixo (o telhado assenta no andar em que você está).
    """
    topos, lajes = [], []
    for it in PLACED:
        sp = it["spec"]
        if nivel_max is not None and sp["tipo"] in ("parede", "piso") and (
                nivel_do_item(it) > nivel_max
                and not (sp["tipo"] == "piso" and sp["z"] <= (nivel_max + 1) * ALT_ANDAR + 0.011)):
            continue                          # (o piso do andar de cima é a laje do andar de baixo)
        if sp["tipo"] == "parede" and sp["var"] not in ("muro", "guarda"):
            a, b = sp["a"], sp["b"]
            if sp["eixo"] == "x":        # a parede toca o retângulo (com 0,6 m de folga nas bordas)
                dentro = a + 1 > x0 and a < x1 and y0 - 0.6 <= b <= y1 + 0.6
            else:
                dentro = a + 1 > y0 and a < y1 and x0 - 0.6 <= b <= x1 + 0.6
            if dentro:
                topos.append(sp["z"] + ALT_PAREDE)
        elif sp["tipo"] == "piso" and x0 <= sp["i"] < x1 and y0 <= sp["j"] < y1:
            lajes.append(sp["z"])
    if not topos:
        return padrao
    topo = max(topos)
    acima = [z for z in lajes if z >= topo - 1e-6]
    return max(acima) if acima else round(topo + TELHADO_K * ESP / 2, 3)


def specs_area(a, b, z, f):
    i0, i1 = min(a[0], b[0]), max(a[0], b[0])
    j0, j1 = min(a[1], b[1]), max(a[1], b[1])
    acao = f["acao"]
    if acao == "telhado":
        eixo = state["eixo_telhado"]
        if eixo == "auto":
            eixo = "x" if (i1 + 1 - i0) >= (j1 + 1 - j0) else "y"
        zt = topo_da_estrutura(i0, i1 + 1, j0, j1 + 1, z, state["nivel"])    # encaixa no topo do andar atual
        return [dict(tipo="telhado", x0=i0, x1=i1 + 1, y0=j0, y1=j1 + 1, z=zt, eixo=eixo,
                     forma=f["forma"], **estilo_atual("roofs"))]
    specs = []
    piso = dict(mat=f["mat"]) if f.get("mat") else estilo_atual("floors")   # laje/calçada/piscina têm material fixo
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            specs.append(dict(tipo="piso", i=i, j=j, z=z, **piso))
    if acao == "comodo":
        estilo = estilo_atual("walls")
        for i in range(i0, i1 + 1):
            for yy in (j0, j1 + 1):
                specs.append(dict(tipo="parede", eixo="x", a=i, b=yy, z=z, var="lisa", **estilo))
        for j in range(j0, j1 + 1):
            for xx in (i0, i1 + 1):
                specs.append(dict(tipo="parede", eixo="y", a=j, b=xx, z=z, var="lisa", **estilo))
    return specs


def plano_z(f=None):
    """Altura do plano em que o mouse "toca" o mundo com a ferramenta atual."""
    f = f or ferramenta()
    if f["modo"] == "area" and f.get("acao") == "telhado":
        return round(state["nivel"] * ALT_ANDAR + ALT_PAREDE, 3)      # topo das paredes do andar atual
    return round(state["z"], 3)


def candidatos():
    """Peças que a ferramenta criaria agora (ou None se não se aplica)."""
    f = ferramenta()
    if state["mouse"] is None:
        return None
    z = plano_z(f)
    p = ponto_plano(*state["mouse"], z)
    if p is None:
        return None
    if f["modo"] == "linha":
        g = (arr(p[0]), arr(p[1]))
        return specs_linha(state["ancora"] or g, g, z, f)
    if f["modo"] == "area":
        c = (math.floor(p[0]), math.floor(p[1]))
        return specs_area(state["ancora"] or c, c, z, f)
    return None


def item_peca(kind, rot, p, z):
    cx, cy = centro_peca(kind, rot, p)
    return montar(dict(tipo="movel", kind=kind, x=cx, y=cy, z=z, rot=rot % 4))


def atualizar_previa():
    if (state["inv"] or state["menu"] or state["rdown"] or state["mouse"] is None
            or state["dragging"] or state["modo"] != "construir"):
        return
    f = ferramenta()
    modo = f["modo"]
    z = round(state["z"], 3)
    if modo in ("linha", "area"):
        specs = candidatos()
        if specs is None:
            limpar_previa()
            return
        chave = (modo, str(specs), state["ancora"] is not None)
        if chave == state["previa_key"]:
            return
        if not specs:                                   # só mostra um marcador no ponto da grade
            p = ponto_plano(*state["mouse"], z)
            gx, gy = arr(p[0]), arr(p[1])
            marc = dict(meshes=[("parede", box(gx - 0.1, gx + 0.1, gy - 0.1, gy + 0.1, z, z + 1.0))])
            mostrar_previa([marc], [], chave)
            return
        itens = [montar(s) for s in specs]
        bons, ruins = [], []
        for it in itens:
            (bons if pode_adicionar(it) else ruins).append(it)
        mostrar_previa(bons, ruins, chave)
    elif modo == "peca":
        p = ponto_plano(*state["mouse"], z)
        if p is None:
            limpar_previa()
            return
        it = item_peca(f["kind"], state["rot"], p, z)
        s = it["spec"]
        chave = ("peca", s["x"], s["y"], z, s["rot"], s["kind"])
        if chave == state["previa_key"]:
            return
        ok = pode_adicionar(it)
        mostrar_previa([it] if ok else [], [] if ok else [it], chave)
    elif modo == "anexo":
        alvo = pick_item(*state["mouse"], filtro=lambda it: it["grupo"] == "parede" and
                         it["spec"]["var"] not in ("muro", "guarda"))
        mostrar_alvo(alvo, "#3ddc84")
    elif modo == "demolir":
        mostrar_alvo(pick_item(*state["mouse"]), "#ff4d4d")
    elif modo == "pintar":
        mostrar_alvo(pick_item(*state["mouse"], filtro=FILTROS_PINTURA[f["alvo"]]), "#3ddc84")
    else:
        limpar_previa()


# --------------------------------------------------------------------------
# Ações
# --------------------------------------------------------------------------
def confirmar_lote(specs):
    """Adiciona as peças que cabem; tudo vira um único passo de desfazer."""
    lote = []
    for s in specs:
        it = montar(s)
        if pode_adicionar(it):
            adicionar(it)
            lote.append(("add", it))
    if lote:
        HIST.append(("lote", lote))
        state["msg"] = ""
        if specs[0]["tipo"] == "telhado":
            state["msg"] = f"Telhado encaixado no topo da estrutura (z = {specs[0]['z']:.2f} m)"
    else:
        state["msg"] = "Nada foi criado (espaço ocupado)."
    hud()


def colocar_peca(x, y):
    f = ferramenta()
    z = round(state["z"], 3)
    p = ponto_plano(x, y, z)
    if p is None:
        return
    it = item_peca(f["kind"], state["rot"], p, z)
    if not pode_adicionar(it):
        aviso("Espaço ocupado!")
        return
    adicionar(it)
    HIST.append(("add", it))
    state["msg"] = ""
    state["previa_key"] = None
    hud()
    atualizar_previa()


def aplicar_anexo(x, y):
    f = ferramenta()
    alvo = pick_item(x, y, filtro=lambda it: it["grupo"] == "parede" and
                     it["spec"]["var"] not in ("muro", "guarda"))
    if alvo is None or alvo["spec"]["var"] == f["var"]:
        return
    novo = montar(dict(alvo["spec"], var=f["var"]))
    remover(alvo)
    adicionar(novo)
    HIST.append(("mov", alvo, novo))
    limpar_previa()
    hud()


def demolir_em(x, y):
    alvo = pick_item(x, y)
    if alvo is None:
        return
    remover(alvo)
    if state["demolindo"] is not None:
        state["demolindo"].append(("del", alvo))
    mostrar_alvo(None, None)


FILTROS_PINTURA = {
    "walls": lambda it: it["spec"]["tipo"] == "parede" and it["spec"]["var"] != "guarda",
    "floors": lambda it: it["spec"]["tipo"] == "piso",
    "roofs": lambda it: it["spec"]["tipo"] == "telhado",
}


def pintar_em(x, y):
    """Aplica a textura e a cor da paleta à peça sob o mouse (paredes, pisos ou telhado)."""
    cat = ferramenta()["alvo"]
    it = pick_item(x, y, FILTROS_PINTURA[cat])
    if it is None:
        return
    novo_spec = {k: v for k, v in it["spec"].items() if k not in ("mat", "tex", "cor")}
    novo_spec.update(estilo_atual(cat))
    if novo_spec == it["spec"]:
        return                                   # já está assim
    novo = montar(novo_spec)
    remover(it)
    adicionar(novo)
    if state["pintando"] is not None:
        state["pintando"].append(("mov", it, novo))
    mostrar_alvo(None, None)


def iniciar_arraste():
    item = state["grab"]
    state.update(dragging=True, drag_item=item, drag_pos=None)
    remover(item)                          # some da casa enquanto está "na mão"


def arrastar(x, y):
    item = state["drag_item"] if state["dragging"] else state["grab"]
    s = item["spec"]
    if not state["dragging"]:
        iniciar_arraste()
        state["rot"] = s["rot"]
    p = ponto_plano(x, y, s["z"])
    if p is None:
        state["drag_pos"] = None
        limpar_previa()
        return
    novo = item_peca(s["kind"], state["rot"], p, s["z"])
    ok = pode_adicionar(novo)
    state["drag_pos"] = (novo, ok)
    ns = novo["spec"]
    mostrar_previa([novo] if ok else [], [] if ok else [novo],
                   ("arrasto", ns["x"], ns["y"], ns["rot"], ok))


def soltar():
    item, pos = state["drag_item"], state["drag_pos"]
    state.update(dragging=False, grab=None, drag_item=None, drag_pos=None)
    limpar_previa()
    if pos is not None and pos[1]:
        adicionar(pos[0])
        HIST.append(("mov", item, pos[0]))
        state["msg"] = ""
        select(pos[0])
    else:
        adicionar(item)                    # lugar inválido: volta para onde estava
        state["msg"] = "Espaço ocupado!" if pos is not None else ""
        select(item)
    state["rot"] = 0


def girar():
    """G: gira o que você vai colocar, o móvel/escada selecionado ou a direção do telhado."""
    f = ferramenta()
    sel = state["selected"]
    if state["dragging"]:
        state["rot"] = (state["rot"] + 1) % 4
        arrastar(*state["mouse"])
        aviso(f"Girado: {state['rot'] * 90}°")
    elif f["modo"] == "peca":                                  # móveis, escadas, árvores... (o fantasma gira)
        state["rot"] = (state["rot"] + 1) % 4
        state["previa_key"] = None
        atualizar_previa()
        aviso(f"{f['curto']}: girado {state['rot'] * 90}°")
    elif f["modo"] == "area" and f.get("acao") == "telhado":
        ciclo = ["auto", "x", "y"]
        state["eixo_telhado"] = ciclo[(ciclo.index(state["eixo_telhado"]) + 1) % 3]
        state["previa_key"] = None
        aviso({"auto": "Cumeeira: automática (ao longo do lado maior)",
               "x": "Cumeeira: ao longo de X", "y": "Cumeeira: ao longo de Y"}[state["eixo_telhado"]])
        atualizar_previa()
    elif sel is not None and sel["spec"]["tipo"] == "movel":
        s_ = sel["spec"]
        rot = (s_["rot"] + 1) % 4
        cx, cy = centro_peca(s_["kind"], rot, (s_["x"], s_["y"]))
        novo = montar(dict(s_, x=cx, y=cy, rot=rot))
        remover(sel)
        if pode_adicionar(novo):
            adicionar(novo)
            HIST.append(("mov", sel, novo))
            select(novo)
            aviso(f"Girado: {rot * 90}°")
        else:
            adicionar(sel)
            aviso("Não cabe girado aqui.")
    elif sel is not None and sel["spec"]["tipo"] == "telhado":
        s_ = sel["spec"]
        novo = montar(dict(s_, eixo="y" if s_["eixo"] == "x" else "x"))
        remover(sel)
        adicionar(novo)
        HIST.append(("mov", sel, novo))
        select(novo)
        aviso("Telhado: cumeeira girada")
    elif sel is not None:
        aviso("Paredes e pisos não giram: desenhe-os na outra direção")
    else:
        aviso("G gira o item que você vai colocar, ou o móvel/telhado selecionado com a Mão")


def apagar():
    it = state["selected"]
    if it is None or state["dragging"]:
        return
    remover(it)
    HIST.append(("del", it))
    select(None)


def desfazer():
    if not HIST or state["dragging"]:
        return
    desfazer_acao(HIST.pop())
    state["previa_key"] = None
    select(None)
    atualizar_previa()


def salvar():
    dados = [it["spec"] for it in PLACED]
    with open(LAYOUT_FILE, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=1, ensure_ascii=False)
    aviso(f"Salvo em {os.path.basename(LAYOUT_FILE)} ({len(dados)} peças)")


def carregar_specs(specs):
    for s in specs:
        if s["tipo"] == "movel" and s["kind"] not in CATALOG:
            continue
        adicionar(montar(s))


def carregar():
    if not os.path.exists(LAYOUT_FILE):
        aviso("Nenhum arquivo salvo ainda.")
        return
    with open(LAYOUT_FILE, encoding="utf-8") as f:
        specs = json.load(f)
    limpar_mundo()
    state["modelo"] = False
    carregar_specs(specs)
    limpar_previa()
    refresh()
    aviso(f"Carregado: {len(PLACED)} peças")


def terreno_vazio():
    limpar_mundo()
    state["modelo"] = False
    limpar_previa()
    refresh()
    aviso("Terreno vazio. Abra o inventário (E) e construa!")


# --------------------------------------------------------------------------
# Casa Modelo (exemplo pronto, feita com as mesmas peças que você usa)
# --------------------------------------------------------------------------
MOVEIS_MODELO = [
    # (móvel, x, y, andar, rotação)
    # térreo: sala de estar
    ("tapete", 2.1, 2.0, 0, 1), ("mesa_centro", 2.1, 2.0, 0, 1), ("sofa", 3.6, 2.0, 0, 1),
    ("tv", 0.45, 2.0, 0, 3), ("planta", 0.65, 0.65, 0, 0), ("planta", 0.65, 3.4, 0, 0),
    ("luminaria", 1.2, 4.6, 0, 0),
    # térreo: escritório
    ("escrivaninha", 2.5, 7.4, 0, 2), ("cadeira", 2.5, 6.6, 0, 0), ("estante", 0.45, 6.0, 0, 3),
    # térreo: sala de jantar
    ("mesa_jantar", 7.5, 2.1, 0, 0),
    ("cadeira", 7.1, 1.25, 0, 0), ("cadeira", 7.9, 1.25, 0, 0),
    ("cadeira", 7.1, 2.95, 0, 2), ("cadeira", 7.9, 2.95, 0, 2),
    ("planta", 9.45, 0.65, 0, 0),
    # térreo: cozinha
    ("bancada", 6.15, 7.4, 0, 2), ("bancada", 7.95, 7.4, 0, 2), ("geladeira", 9.3, 7.35, 0, 2),
    ("bancada", 7.0, 5.5, 0, 0), ("cadeira", 6.6, 4.75, 0, 0), ("cadeira", 7.4, 4.75, 0, 0),
    # superior: quarto de casal
    ("cama_casal", 1.35, 3.0, 1, 3), ("criado", 0.5, 1.9, 1, 3), ("criado", 0.5, 4.1, 1, 3),
    ("tapete", 3.0, 3.0, 1, 0), ("guarda_roupa", 4.6, 1.6, 1, 1), ("luminaria", 4.55, 3.0, 1, 0),
    # superior: escritório
    ("escrivaninha", 2.5, 7.4, 1, 2), ("cadeira", 2.5, 6.6, 1, 0), ("estante", 0.45, 6.0, 1, 3),
    # superior: quarto de hóspedes
    ("cama_solteiro", 6.5, 6.64, 1, 2), ("criado", 7.35, 7.5, 1, 2),
    ("escrivaninha", 8.3, 7.4, 1, 2), ("cadeira", 8.3, 6.6, 1, 0),
    ("guarda_roupa", 9.45, 6.6, 1, 1),
    # superior: banheiro
    ("banheira", 8.4, 0.63, 1, 0), ("vaso", 6.0, 0.58, 1, 0), ("pia", 7.0, 3.65, 1, 2),
]


def gerar_casa_modelo():
    S = []
    Z0, Z1, Z2 = 0.0, ALT_ANDAR, 2 * ALT_ANDAR
    buraco = {(3, j) for j in range(3, 7)}                 # abertura da escada no piso de cima
    for i in range(10):
        for j in range(8):
            S.append(dict(tipo="piso", i=i, j=j, z=Z0,
                          mat="ceramica" if (i >= 5 and j >= 4) else "madeira"))
            if (i, j) not in buraco:
                S.append(dict(tipo="piso", i=i, j=j, z=Z1,
                              mat="ceramica" if (i >= 5 and j < 4) else "madeira"))
            S.append(dict(tipo="piso", i=i, j=j, z=Z2, mat="concreto"))
    for i in range(3, 6):                                   # varanda de entrada
        for j in (-2, -1):
            S.append(dict(tipo="piso", i=i, j=j, z=Z0, mat="calcada"))
    for j in range(-9, -2):                                 # caminho até a rua
        S.append(dict(tipo="piso", i=4, j=j, z=Z0, mat="calcada"))

    def par(ax, a, b, z, mat, var="lisa"):
        S.append(dict(tipo="parede", eixo=ax, a=a, b=b, z=z, mat=mat, var=var))

    for z, terreo in ((Z0, True), (Z1, False)):
        jan_frente = {1, 2, 7, 8} if terreo else {1, 2, 4, 7, 8}
        for a in range(10):
            par("x", a, 0, z, "tijolo",
                "porta" if (terreo and a == 4) else ("janela" if a in jan_frente else "lisa"))
            par("x", a, 8, z, "tijolo", "janela" if a in (1, 2, 6, 7) else "lisa")
        for a in range(8):
            v = "janela" if a in (2, 3, 4) else "lisa"
            par("y", a, 0, z, "tijolo", v)
            par("y", a, 10, z, "tijolo", v)
            par("y", a, 5, z, "branca", "porta" if a == 3 else "lisa")
        for a in range(5, 10):
            par("x", a, 4, z, "branca", "porta" if a == 7 else "lisa")
    for a in range(3, 7):                                   # guarda-corpo da abertura da escada
        par("y", a, 3, Z1, "branca", "guarda")
        par("y", a, 4, Z1, "branca", "guarda")
    par("x", 3, 3, Z1, "branca", "guarda")

    S.append(dict(tipo="telhado", x0=0, x1=10, y0=0, y1=8, z=Z2, eixo="x", forma="duas"))
    S.append(dict(tipo="movel", kind="escada", x=3.5, y=5.0, z=Z0, rot=0))
    S.append(dict(tipo="movel", kind="chamine", x=7.95, y=5.75, z=7.0, rot=0))
    for zt in (Z1 - LAJE, Z2 - LAJE):                       # luminárias de teto
        for lx, ly in ((2.4, 2.0), (2.4, 6.0), (7.4, 2.0), (7.4, 6.0)):
            S.append(dict(tipo="movel", kind="luminaria_teto", x=lx, y=ly, z=zt, rot=0))
    for kind, x, y, nivel, rot in MOVEIS_MODELO:
        S.append(dict(tipo="movel", kind=kind, x=x, y=y, z=(Z0, Z1)[nivel], rot=rot))
    return S


def casa_modelo():
    limpar_mundo()
    carregar_specs(gerar_casa_modelo())
    state["modelo"] = True
    state["z"] = 0.0
    limpar_previa()
    refresh()
    atualizar_grade()
    aviso("Casa Modelo carregada. Você pode editar tudo (E abre o inventário).")


# --------------------------------------------------------------------------
# Eventos de mouse e teclado
# --------------------------------------------------------------------------
def _inter():
    return plotter.iren.interactor


def _pos():
    return _inter().GetEventPosition()


def on_left_press(obj, event):
    x, y = _pos()
    state["ui_click"] = ui_click(x, y)
    if state["ui_click"] or state["inv"] or state["menu"] or state["modo"] != "construir":
        return
    state["ldown"] = (x, y)
    state["mouse"] = (x, y)
    f = ferramenta()
    modo = f["modo"]
    z = plano_z(f)
    if modo == "mao":
        state["grab"] = pick_item(x, y)
    elif modo == "linha":
        p = ponto_plano(x, y, z)
        state["ancora"] = None if p is None else (arr(p[0]), arr(p[1]))
        state["previa_key"] = None
    elif modo == "area":
        p = ponto_plano(x, y, z)
        state["ancora"] = None if p is None else (math.floor(p[0]), math.floor(p[1]))
        state["previa_key"] = None
    elif modo == "demolir":
        state["demolindo"] = []
        demolir_em(x, y)
    elif modo == "pintar":
        state["pintando"] = []
        pintar_em(x, y)


def on_left_release(obj, event):
    x, y = _pos()
    d0, state["ldown"] = state["ldown"], None
    if state["ui_click"]:
        state["ui_click"] = False
        return
    if d0 is None:
        return
    state["mouse"] = (x, y)
    f = ferramenta()
    modo = f["modo"]
    if state["dragging"]:
        soltar()
    elif modo == "mao":
        if math.hypot(x - d0[0], y - d0[1]) <= 5:
            select(state["grab"])               # clique: seleciona (ou limpa a seleção)
        state["grab"] = None
    elif modo in ("linha", "area"):
        specs = candidatos()
        state["ancora"] = None
        limpar_previa()
        if specs:
            confirmar_lote(specs)
        atualizar_previa()
    elif modo == "peca":
        colocar_peca(x, y)
    elif modo == "anexo":
        aplicar_anexo(x, y)
    elif modo == "demolir":
        feitos, state["demolindo"] = state["demolindo"], None
        if feitos:
            HIST.append(feitos[0] if len(feitos) == 1 else ("lote", feitos))
            hud()
    elif modo == "pintar":
        feitos, state["pintando"] = state["pintando"] or [], None
        if feitos:
            HIST.append(feitos[0] if len(feitos) == 1 else ("lote", feitos))
            hud()


def on_right_press(obj, event):
    cancelar_voo()
    state["rdown"] = True
    state["mouse"] = _pos()


def on_right_release(obj, event):
    state["rdown"] = False


def on_move(obj, event):
    x, y = _pos()
    anterior, state["mouse"] = state["mouse"], (x, y)
    if state["rdown"]:
        if anterior is not None:
            olhar(x - anterior[0], y - anterior[1])
        return
    if state["inv"] or state["menu"] or state["ldown"] is None:
        ui_hover(x, y)
    if state["inv"] or state["menu"] or state["modo"] != "construir":
        return
    if state["ldown"] is not None:
        d0 = state["ldown"]
        modo = ferramenta()["modo"]
        if modo == "mao":
            g = state["grab"]
            if g is not None and g["grupo"] in ("movel", "tapete") and (
                    state["dragging"] or math.hypot(x - d0[0], y - d0[1]) > 5):
                arrastar(x, y)
        elif modo == "demolir":
            demolir_em(x, y)
        elif modo == "pintar":
            pintar_em(x, y)
        else:
            atualizar_previa()
        return
    state["previa_suja"] = True


def on_wheel_forward(obj, event):
    roda(+1, bool(_inter().GetShiftKey()))


def on_wheel_backward(obj, event):
    roda(-1, bool(_inter().GetShiftKey()))


def nome_do_andar(n):
    return "Térreo" if n == 0 else f"{n}º andar"


def definir_modo(modo):
    """Modo "construir" (edita, mostra a grade) ou "visualizar" (só olhar; nada pode ser alterado)."""
    if modo == state["modo"]:
        return
    if state["dragging"]:
        soltar()
    state.update(ancora=None, grab=None, demolindo=None, pintando=None, inv=False)
    state["modo"] = modo
    limpar_previa()
    select(None)
    if modo == "construir":
        state["z"] = state["nivel"] * ALT_ANDAR                     # plano no piso do andar atual
        msg = f"MODO CONSTRUÇÃO  -  {nome_do_andar(state['nivel'])}   (B volta a só visualizar)"
    else:
        msg = "MODO VISUALIZAÇÃO  -  só olhar   (B para construir)"
    refresh()                                                       # andares de cima somem/aparecem
    layout_ui()
    atualizar_ui()
    atualizar_grade()
    aviso(msg)


def alternar_modo():
    definir_modo("visualizar" if state["modo"] == "construir" else "construir")


def definir_nivel(n):
    """Troca o andar em que se constrói. O que está acima dele fica escondido, o de baixo continua à vista."""
    n = int(np.clip(n, 0, NIVEL_MAX))
    if n == state["nivel"]:
        aviso(f"Andar: {nome_do_andar(n)}" + ("  (é o último)" if n == NIVEL_MAX else ""))
        return
    state["nivel"] = n
    state["z"] = n * ALT_ANDAR
    state.update(ancora=None)
    limpar_previa()
    refresh()
    atualizar_grade()
    layout_ui()
    atualizar_ui()
    aviso(f"Andar: {nome_do_andar(n)}")


def alternar_telhado():
    state["mostrar_telhado"] = not state["mostrar_telhado"]
    refresh()
    aviso("Telhados visíveis ao construir" if state["mostrar_telhado"] else "Telhados escondidos ao construir")


def so_construindo(fn):
    """Atalho que só vale no modo construção."""
    def agir():
        if state["modo"] != "construir":
            aviso("Modo visualização: aperte B para construir")
            return
        fn()
    return agir


def esc():
    """Esc fecha o que estiver aberto; depois volta para a Mão; com tudo fechado abre o menu."""
    cancelar_voo()
    if state["menu"]:
        alternar_menu(False)
    elif state["inv"]:
        alternar_inventario(False)
    elif state["ancora"] is not None:
        state["ancora"] = None
        limpar_previa()
    elif state["modo"] == "construir" and (state["slot"] != 0 or state["selected"] is not None):
        select(None)
        selecionar_slot(0)
    else:
        alternar_menu(True)


def altura(direcao, grande):
    if grande:
        definir_nivel(state["nivel"] + direcao)        # PgUp/PgDn (ou setas): sobe/desce um andar
    else:
        mudar_altura(direcao * 0.25)                   # [ ]: ajuste fino dentro do andar


def mover_corte(delta):
    if corte_ativo["on"]:
        update_cut(CUT["n"], CUT["o"] + CUT["n"] * delta)
        plotter.render()


def ciclar_corte():
    definir_corte((CUT["i"] + 1) % len(CUT_MODES))


def definir_corte(i):
    CUT["i"] = i
    _, n = CUT_MODES[CUT["i"]]
    if n is None:
        corte_ativo["on"] = False
        update_cut(CUT["n"], CUT["o"])
    else:
        corte_ativo["on"] = True
        update_cut(n, CENTRO)
    hud()
    plotter.render()
    atualizar_previa()


def alternar_ajuda():
    """Tecla K: abre o menu direto na lista de comandos."""
    alternar_menu(not (state["menu"] and state["menu_aba"] == "comandos"), "comandos")


def shift():
    return bool(_inter().GetShiftKey())


TECLAS = {
    "tab": trocar_camera,
    "e": alternar_inventario,
    "escape": esc,
    "g": girar,
    "delete": apagar,
    "backspace": apagar,
    "z": desfazer,
    "c": ciclar_corte,
    "comma": lambda: mover_corte(-0.5),
    "period": lambda: mover_corte(0.5),
    "bracketleft": lambda: altura(-1, shift()),
    "bracketright": lambda: altura(+1, shift()),
    "braceleft": lambda: altura(-1, True),
    "braceright": lambda: altura(+1, True),
    "prior": lambda: altura(+1, True),
    "next": lambda: altura(-1, True),
    "o": abrir_portas,
    "n": proxima_hora,
    "t": alternar_ciclo,
    "h": alternar_sombras,
    "p": iniciar_tour,
    "f12": gerar_relatorio,
    "f5": salvar,
    "f9": carregar,
    "f6": terreno_vazio,
    "f7": casa_modelo,
    "k": alternar_ajuda,
}
for _i in range(1, 10):
    TECLAS[str(_i)] = (lambda i=_i: selecionar_slot(i - 1))
TECLAS.update({"b": alternar_modo, "y": alternar_telhado,
               "up": lambda: altura(+1, True), "down": lambda: altura(-1, True)})
for _k in ["e", "g", "delete", "backspace", "z", "prior", "next", "up", "down", "bracketleft",
           "bracketright", "braceleft", "braceright"] + [str(_i) for _i in range(1, 10)]:
    TECLAS[_k] = so_construindo(TECLAS[_k])
for _tecla, _vista in TECLAS_VISTAS.items():
    TECLAS[_tecla] = (lambda v=_vista: ir_para_vista(v))


def on_key_press(obj, event):
    k = _inter().GetKeySym().lower()
    agora = time.perf_counter()
    # repetição automática do teclado (tecla segurada) não conta como novo aperto; se a tecla ficou
    # "presa" porque o soltar não chegou, um novo aperto depois de 0,6 s volta a funcionar
    repeticao = k in state["keys"] and agora - state["key_t"].get(k, 0.0) < 0.6
    state["key_t"][k] = agora
    state["keys"].add(k)
    if repeticao:
        return
    if state["voo"] is not None and k in TECLAS_MOV:
        cancelar_voo()
    acao = TECLAS.get(k)
    if acao:
        acao()


def on_key_release(obj, event):
    state["keys"].discard(_inter().GetKeySym().lower())


def ligar_eventos():
    """
    Liga nossos tratadores ANTES dos do estilo padrão do VTK/PyVista e interrompe a
    propagação do evento. Assim teclas como 'w' (wireframe), 's', 'r' ou 'q' do estilo
    padrão não fazem mais nada, e o mouse não gira a câmera "por baixo dos panos".
    """
    interactor = plotter.iren.interactor

    def ligar(evento, fn):
        cmd = {}

        def cb(obj, ev):
            try:
                fn(obj, ev)
            except Exception:
                traceback.print_exc()
            finally:
                c = cmd.get("c")
                if c is not None:
                    c.SetAbortFlag(1)

        tag = interactor.AddObserver(evento, cb, 100.0)
        try:
            cmd["c"] = interactor.GetCommand(tag)
        except Exception:
            cmd["c"] = None

    nada = lambda o, e: None
    ligar("LeftButtonPressEvent", on_left_press)
    ligar("LeftButtonReleaseEvent", on_left_release)
    ligar("RightButtonPressEvent", on_right_press)
    ligar("RightButtonReleaseEvent", on_right_release)
    ligar("MiddleButtonPressEvent", nada)
    ligar("MiddleButtonReleaseEvent", nada)
    ligar("MouseMoveEvent", on_move)
    ligar("MouseWheelForwardEvent", on_wheel_forward)
    ligar("MouseWheelBackwardEvent", on_wheel_backward)
    ligar("KeyPressEvent", on_key_press)
    ligar("KeyReleaseEvent", on_key_release)
    ligar("CharEvent", nada)                      # <- era isto que ligava o wireframe com a tecla W
    plotter.iren.add_observer("ExitEvent", lambda o, e: state.update(rodando=False))


# --------------------------------------------------------------------------
# Passo da animação (chamado a cada volta do laço principal)
# --------------------------------------------------------------------------
def passo(dt, agora):
    if UI["win"] != tuple(plotter.window_size):
        layout_ui()
    if state["msg"] and agora > state["msg_ate"]:
        state["msg"] = ""
        hud()
        plotter.render()
    if state["dica_ate"] and agora > state["dica_ate"]:
        state["dica_ate"] = 0.0
        UI["dica"].mostrar(False)
        plotter.render()
    mover_camera(dt)
    mexeu = redesenhar_sujos()
    if animar_portas(dt) or mexeu:
        plotter.render()
    if state["ciclo"]:
        state["hora"] = (state["hora"] + dt * 0.6) % 24      # 24 h em 40 s
        atualizar_ceu()
        plotter.render()
    if state["voo"] is not None:
        passo_voo(agora)
    if state["previa_suja"] and agora - state["previa_t"] > 0.06:
        state["previa_suja"] = False
        state["previa_t"] = agora
        atualizar_previa()
    if (state["ciclo"] or state["voo"] is not None) and agora - state["hud_t"] > 0.5:
        state["hud_t"] = agora
        hud()


# --------------------------------------------------------------------------
# Início
# --------------------------------------------------------------------------
etapa("Montando a interface...")
criar_ui()
layout_ui()
update_cut(CUT["n"], CUT["o"])
atualizar_ceu()
if INICIAR_COM_CASA_MODELO:
    casa_modelo()
else:
    state["msg"] = "B: modo construção   |   Engrenagem ou Esc: menu   |   F7: casa modelo"

olhar_para(cam["pos"], (5, 4, 1.0))
hud()
aplicar_camera()
ligar_eventos()

# Abre a janela sem travar o programa e roda o laço de eventos aqui mesmo.
etapa("Abrindo a janela...")
plotter.show(interactive_update=True, auto_close=False)
plotter.render = _pedir_render                   # daqui em diante o desenho é pedido e feito UMA vez por quadro
etapa("Janela aberta.")
state["janela_pronta"] = True
layout_ui()                                      # agora dá para medir os textos de verdade
state["msg_visto"] = ""                          # (reinicia a contagem para o aviso inicial)
hud()
if SOMBRAS_PADRAO:
    etapa("Ligando as sombras (se o programa fechar aqui, rode com --seguro)...")
    alternar_sombras(True)
etapa("Pronto! Feche a janela para sair.")
if "--construir" in sys.argv:                    # --construir: já abre no modo construção
    definir_modo("construir")
if "--tour" in sys.argv:                         # --tour: começa o tour automático sozinho
    iniciar_tour()

erros = 0
inicio = ultimo = time.perf_counter()
motivo = None
while state["rodando"]:
    if plotter.iren is None or plotter.render_window is None:
        motivo = "a janela foi fechada"
        break
    try:
        plotter.iren.process_events()
    except Exception:
        traceback.print_exc()
        motivo = "erro ao processar os eventos da janela"
        break
    agora = time.perf_counter()
    dt = min(agora - ultimo, 0.1)
    ultimo = agora
    try:
        passo(dt, agora)
    except Exception:
        traceback.print_exc()
        erros += 1
        if erros > 5:
            motivo = "erros repetidos"
            break
    if state["render_pedido"]:
        try:
            renderizar_agora()                   # no máximo um desenho por volta, não um por evento do mouse
        except Exception:
            traceback.print_exc()
    resto = 1 / 90 - (time.perf_counter() - agora)
    if resto > 0:
        time.sleep(resto)

duracao = time.perf_counter() - inicio
try:
    plotter.close()
except Exception:
    pass
if duracao < 5.0:
    print(f"\nO programa terminou depois de poucos segundos ({motivo or 'a janela enviou o sinal de saída'}).")
    print(f"Se aparecer algum erro acima, copie-o. O log fica em: {LOG_ERRO}")
    pausar()
