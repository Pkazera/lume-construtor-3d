"""
modo_construcao.py - lógica de "Modo Compra / Modo Construção" (estilo The Sims)

Módulo independente (só biblioteca padrão, Python 3.10+) que se integra ao
visualizador_lume.py: o catálogo diz o que existe, a grade guarda o estado das células,
as funções de construção geram paredes/pisos e o módulo do telhado resolve a altura.

  1. Catálogo ......... FurnitureItem, Catalog (by_room / by_function)
  2. Materiais ........ MATERIALS (texturas + cores hex de paredes, pisos e telhados)
  3. Construção ....... Grid, snap_to_grid, Grid.build_room, WallSet.insert_opening
  4. Telhado .......... roof_base_z, detect_roof_base_z, gable_roof

Rode `python modo_construcao.py` para ver uma demonstração.
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field, replace
from typing import Callable, Iterable, Mapping, Protocol, Sequence

# ============================================================================
# Constantes e tipos
# ============================================================================
TILE_M = 1.0                 # 1 célula da grade = 1 metro
WALL_HEIGHT = 3.0            # altura de uma parede
SLAB = 0.2                   # espessura de pisos/lajes
STORY_HEIGHT = WALL_HEIGHT + SLAB    # distância de piso a piso (parede + laje)
WALL_THICKNESS = 0.2
ROOF_PITCH_TAN = 0.55        # tangente da inclinação do telhado (~28,8 graus)

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]
Cell = tuple[int, int]

ROOMS: tuple[str, ...] = ("kitchen", "bathroom", "bedroom", "living_room")
FUNCTIONS: tuple[str, ...] = ("comfort", "surfaces", "plumbing", "appliances", "lighting", "decor")
ALL_ROTATIONS: tuple[int, ...] = (0, 90, 180, 270)


# ============================================================================
# 1. CATÁLOGO (Modo Compra)
# ============================================================================
@dataclass(frozen=True, slots=True)
class FurnitureItem:
    """Um objeto à venda no Modo Compra."""
    id: str
    name: str
    dimensions: tuple[int, int]                    # (largura, comprimento) em células da grade
    cost: int                                      # preço (R$)
    allowed_rotations: tuple[int, ...] = ALL_ROTATIONS
    rooms: tuple[str, ...] = ()                    # em que cômodos aparece (filtro by_room)
    function: str = "decor"                        # categoria global (filtro by_function)
    model_kind: str | None = None                  # chave no CATALOG do visualizador_lume.py

    def footprint(self, rotation: int = 0) -> tuple[int, int]:
        """Células ocupadas (largura, comprimento) para uma rotação permitida."""
        if rotation not in self.allowed_rotations:
            raise ValueError(f"{self.id}: rotação {rotation} não permitida {self.allowed_rotations}")
        w, l = self.dimensions
        return (l, w) if rotation % 180 else (w, l)


def _item(id_: str, name: str, dims: tuple[int, int], cost: int, room: str, function: str,
          model: str | None = None, rotations: tuple[int, ...] = ALL_ROTATIONS) -> FurnitureItem:
    return FurnitureItem(id_, name, dims, cost, rotations, (room,), function, model)


DEFAULT_ITEMS: tuple[FurnitureItem, ...] = (
    # --- cozinha
    _item("counter", "Bancada / balcão", (2, 1), 450, "kitchen", "surfaces", "bancada"),
    _item("fridge", "Geladeira", (1, 1), 3200, "kitchen", "appliances", "geladeira"),
    _item("stove", "Fogão", (1, 1), 1800, "kitchen", "appliances", "fogao"),
    _item("microwave", "Micro-ondas", (1, 1), 700, "kitchen", "appliances", "microondas"),
    _item("sink_kitchen", "Pia de cozinha", (2, 1), 900, "kitchen", "plumbing", "pia_cozinha"),
    _item("cabinet", "Armário de cozinha", (1, 1), 380, "kitchen", "surfaces", "armario_cozinha"),
    _item("trash", "Lixeira", (1, 1), 90, "kitchen", "decor", "lixeira", rotations=(0,)),
    # --- banheiro
    _item("toilet", "Vaso sanitário", (1, 1), 600, "bathroom", "plumbing", "vaso"),
    _item("sink_bathroom", "Pia de banheiro", (1, 1), 520, "bathroom", "plumbing", "pia"),
    _item("shower", "Chuveiro / box", (1, 1), 1100, "bathroom", "plumbing", "chuveiro"),
    _item("bathtub", "Banheira", (2, 1), 2400, "bathroom", "plumbing", "banheira"),
    _item("mirror", "Espelho", (1, 1), 150, "bathroom", "decor", "espelho"),
    # --- quarto
    _item("bed_double", "Cama de casal", (2, 2), 2200, "bedroom", "comfort", "cama_casal"),
    _item("bed_single", "Cama de solteiro", (1, 2), 1200, "bedroom", "comfort", "cama_solteiro"),
    _item("wardrobe", "Guarda-roupa", (2, 1), 1700, "bedroom", "surfaces", "guarda_roupa"),
    _item("nightstand", "Criado-mudo", (1, 1), 260, "bedroom", "surfaces", "criado"),
    _item("lamp", "Abajur", (1, 1), 140, "bedroom", "lighting", "luminaria", rotations=(0,)),
    # --- sala
    _item("sofa", "Sofá", (2, 1), 2100, "living_room", "comfort", "sofa"),
    _item("armchair", "Poltrona", (1, 1), 950, "living_room", "comfort", "poltrona"),
    _item("tv_stand", "Rack", (2, 1), 800, "living_room", "surfaces", "rack"),
    _item("tv", "TV", (1, 1), 1500, "living_room", "appliances", "tv_tela"),
    _item("coffee_table", "Mesa de centro", (1, 1), 420, "living_room", "surfaces", "mesa_centro"),
    _item("bookshelf", "Estante", (1, 1), 640, "living_room", "surfaces", "estante"),
)


ROOM_LABELS: dict[str, str] = {"kitchen": "Cozinha", "bathroom": "Banheiro", "bedroom": "Quarto",
                               "living_room": "Sala"}
FUNCTION_LABELS: dict[str, str] = {"comfort": "Conforto", "surfaces": "Superfícies", "plumbing": "Hidráulica",
                                   "appliances": "Eletro", "lighting": "Iluminação", "decor": "Decoração"}


class Catalog:
    """Catálogo com índices duplos: por cômodo (by_room) e por função (by_function)."""

    def __init__(self, items: Iterable[FurnitureItem] = DEFAULT_ITEMS) -> None:
        self._items: dict[str, FurnitureItem] = {}
        by_room: defaultdict[str, list[FurnitureItem]] = defaultdict(list)
        by_function: defaultdict[str, list[FurnitureItem]] = defaultdict(list)
        for it in items:
            if it.id in self._items:
                raise ValueError(f"id duplicado: {it.id}")
            if it.function not in FUNCTIONS:
                raise ValueError(f"{it.id}: função desconhecida '{it.function}'")
            for room in it.rooms:
                if room not in ROOMS:
                    raise ValueError(f"{it.id}: cômodo desconhecido '{room}'")
                by_room[room].append(it)
            by_function[it.function].append(it)
            self._items[it.id] = it
        self.by_room: dict[str, list[FurnitureItem]] = {r: by_room.get(r, []) for r in ROOMS}
        self.by_function: dict[str, list[FurnitureItem]] = {f: by_function.get(f, []) for f in FUNCTIONS}

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self._items.values())

    def get(self, item_id: str) -> FurnitureItem:
        return self._items[item_id]

    def search(self, *, room: str | None = None, function: str | None = None,
               max_cost: int | None = None, text: str | None = None) -> list[FurnitureItem]:
        """Filtros combináveis (como a barra de busca do Modo Compra), do mais barato ao mais caro."""
        pool: Iterable[FurnitureItem] = self._items.values()
        if room is not None:
            pool = self.by_room[room]
        found = [it for it in pool
                 if (function is None or it.function == function)
                 and (max_cost is None or it.cost <= max_cost)
                 and (text is None or text.lower() in it.name.lower())]
        return sorted(found, key=lambda it: it.cost)


# ============================================================================
# 2. TEXTURAS E PALETAS
#    MATERIALS[categoria][textura] = {"label": ..., "colors": {grupo: {cor: "#hex"}}}
# ============================================================================
_WALL_NEUTRAL = {"white": "#F4F1EA", "off_white": "#E9E4D8", "light_gray": "#CBCDD0", "graphite": "#4A4D52"}
_WALL_PASTEL = {"mint": "#CDE8D8", "sky": "#CFE3F2", "blush": "#F2D5D0", "butter": "#F7EBC0",
                "lavender": "#DAD3EC"}
_WALL_ACCENT = {"terracotta": "#C2674A", "navy": "#2F4B6E", "forest": "#2F5D45", "mustard": "#D9A21B",
                "burgundy": "#7A2E3A"}

MATERIALS: dict[str, dict[str, dict]] = {
    "walls": {
        "matte_paint": {"label": "Tinta fosca",
                        "colors": {"neutral": _WALL_NEUTRAL, "pastel": _WALL_PASTEL, "accent": _WALL_ACCENT}},
        "drywall": {"label": "Drywall liso",
                    "colors": {"neutral": {"white": "#F7F6F2", "light_gray": "#D6D7D9"}}},
        "brick": {"label": "Tijolo aparente",
                  "colors": {"neutral": {"white_wash": "#E7E1D6", "dark": "#5C3A32"},
                             "accent": {"natural_red": "#A8503C", "ocher": "#C98B5A"}}},
        "tile": {"label": "Azulejo",
                 "colors": {"neutral": {"white": "#F2F5F6", "gray": "#B9C0C4"},
                            "pastel": {"mint": "#BFE3D3", "sky": "#BBD9EC"},
                            "accent": {"navy": "#2F4B6E"}}},
        "wallpaper": {"label": "Papel de parede",
                      "colors": {"pastel": _WALL_PASTEL, "accent": _WALL_ACCENT}},
    },
    "floors": {
        "wood_planks": {"label": "Tábuas de madeira",
                        "colors": {"wood": {"oak": "#C9A06B", "walnut": "#6B4A33", "ash": "#D8C3A0",
                                            "cherry": "#9A4E34"}}},
        "polished_porcelain": {"label": "Porcelanato polido",
                               "colors": {"stone": {"white": "#ECEDEE", "beige": "#D8CDB8",
                                                    "gray": "#9EA3A8", "black": "#2B2D31"}}},
        "carpet": {"label": "Carpete",
                   "colors": {"fabric": {"gray": "#8C8E92", "beige": "#CDBFA7", "navy": "#35475F",
                                         "burgundy": "#7A3340"}}},
        "burnt_cement": {"label": "Cimento queimado",
                         "colors": {"cement": {"light": "#B9B6B0", "medium": "#8E8C88", "graphite": "#5B5C5E"}}},
    },
    "roofs": {
        "ceramic_tile": {"label": "Telha cerâmica",
                         "colors": {"clay": {"terracotta": "#B4533C", "red_clay": "#A3422F", "sand": "#D2A878"}}},
        "slate": {"label": "Ardósia",
                  "colors": {"stone": {"graphite": "#3D4044", "blue_gray": "#4F5B66", "charcoal": "#2A2C30"}}},
        "metal_panels": {"label": "Painéis metálicos",
                         "colors": {"metal": {"graphite": "#4A4F54", "silver": "#B8BEC4",
                                              "copper": "#B8704A", "green": "#3E6B55"}}},
    },
}

# texturas deste módulo -> texturas/materiais do visualizador_lume.py
SCRIPT_MATERIAL: dict[str, str] = {
    "brick": "tijolo", "matte_paint": "branca", "drywall": "branca", "tile": "ceramica",
    "wood_planks": "madeira", "polished_porcelain": "ceramica", "burnt_cement": "concreto",
    "ceramic_tile": "telhado",
}


TEXTURE_LABELS: dict[str, str] = {
    "matte_paint": "Tinta", "drywall": "Drywall", "brick": "Tijolo", "tile": "Azulejo", "wallpaper": "Papel",
    "wood_planks": "Madeira", "polished_porcelain": "Porcel.", "carpet": "Carpete", "burnt_cement": "Cimento",
    "ceramic_tile": "Cerâm.", "slate": "Ardósia", "metal_panels": "Metal",
}


def iter_colors(category: str, texture: str) -> list[tuple[str, str]]:
    """Todas as cores de uma textura, na ordem do dicionário: [(id, '#hex'), ...]."""
    return [(cid, hx) for grupo in MATERIALS[category][texture]["colors"].values() for cid, hx in grupo.items()]


def hex_for(category: str, texture: str, color: str) -> str:
    """Cor hexadecimal de uma combinação válida; KeyError se a textura não tiver essa cor."""
    for group in MATERIALS[category][texture]["colors"].values():
        if color in group:
            return group[color]
    raise KeyError(f"{category}/{texture}: cor '{color}' não existe")


def hex_to_rgb01(hex_color: str) -> tuple[float, float, float]:
    """'#C9A06B' -> (0.79, 0.63, 0.42), o formato que o PyVista aceita."""
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))  # type: ignore[return-value]


# ============================================================================
# 3. FACILITAÇÃO DA CONSTRUÇÃO
# ============================================================================
# ---- 3.1 Do mouse para a grade -------------------------------------------------
class GridProjector(Protocol):
    def snap_to_grid(self, mouse_x: float, mouse_y: float) -> Cell: ...


@dataclass(slots=True)
class OrthoProjector:
    """Vista 2D de cima: um pixel de tela -> uma célula."""
    tile_px: float = 32.0
    origin_px: Vec2 = (0.0, 0.0)       # onde fica o canto (0, 0) do terreno na tela
    zoom: float = 1.0
    y_down: bool = True                # True: y da tela cresce para baixo (padrão de janelas)

    def snap_to_grid(self, mouse_x: float, mouse_y: float) -> Cell:
        size = self.tile_px * self.zoom
        dx = mouse_x - self.origin_px[0]
        dy = (mouse_y - self.origin_px[1]) if self.y_down else (self.origin_px[1] - mouse_y)
        return math.floor(dx / size), math.floor(dy / size)


@dataclass(slots=True)
class RayPlaneProjector:
    """Vista 3D: o raio do mouse cruza o plano de construção. ray_fn é o mouse_ray() do visualizador."""
    ray_fn: Callable[[float, float], tuple[Sequence[float], Sequence[float]]]
    plane_z: float = 0.0

    def world_point(self, mouse_x: float, mouse_y: float) -> Vec3 | None:
        origin, direction = self.ray_fn(mouse_x, mouse_y)
        if abs(direction[2]) < 1e-9:
            return None
        t = (self.plane_z - origin[2]) / direction[2]
        if t <= 0:
            return None
        return tuple(o + t * d for o, d in zip(origin, direction))  # type: ignore[return-value]

    def snap_to_grid(self, mouse_x: float, mouse_y: float) -> Cell:
        p = self.world_point(mouse_x, mouse_y)
        if p is None:
            raise ValueError("o raio do mouse não cruza o plano de construção")
        return math.floor(p[0] / TILE_M), math.floor(p[1] / TILE_M)

    def snap_to_vertex(self, mouse_x: float, mouse_y: float) -> Cell:
        """Cruzamento de linhas da grade mais próximo (é onde as paredes começam e terminam)."""
        p = self.world_point(mouse_x, mouse_y)
        if p is None:
            raise ValueError("o raio do mouse não cruza o plano de construção")
        return math.floor(p[0] / TILE_M + 0.5), math.floor(p[1] / TILE_M + 0.5)


_active_projector: GridProjector | None = None


def set_projector(projector: GridProjector) -> None:
    """Define a vista atual (2D ou 3D) usada por snap_to_grid()."""
    global _active_projector
    _active_projector = projector


def snap_to_grid(mouse_x: float, mouse_y: float) -> tuple[int, int]:
    """Coordenadas de tela (pixels) -> índices (x, y) da matriz da grade."""
    if _active_projector is None:
        raise RuntimeError("chame set_projector(...) antes de usar snap_to_grid")
    return _active_projector.snap_to_grid(mouse_x, mouse_y)


# ---- 3.2 Paredes, vãos (portas/janelas) ------------------------------------------
OPENING_PRESETS: dict[str, tuple[float, float]] = {"door": (0.0, 2.2), "window": (0.9, 2.3)}  # (peitoril, verga)


@dataclass(frozen=True, slots=True)
class Opening:
    kind: str            # "door" | "window"
    sill: float          # altura do peitoril (0 = porta)
    head: float          # altura do topo do vão (verga)


@dataclass(slots=True)
class Wall:
    """Trecho reto de parede. axis 'x': corre ao longo de x, na linha y = line (e vice-versa)."""
    axis: str
    line: float
    start: float
    end: float
    z: float = 0.0
    height: float = WALL_HEIGHT
    texture: str = "matte_paint"
    color: str = "white"
    opening: Opening | None = None

    @property
    def length(self) -> float:
        return self.end - self.start

    def contains(self, x: float, y: float, tol: float = 0.15) -> bool:
        along, across = (x, y) if self.axis == "x" else (y, x)
        return (self.start - tol <= along <= self.end + tol
                and abs(across - self.line) <= WALL_THICKNESS / 2 + tol)

    def solid_ranges(self) -> list[tuple[float, float]]:
        """Faixas de altura (relativas à base) que continuam sólidas. É o "espaço limpo" do vão."""
        if self.opening is None:
            return [(0.0, self.height)]
        faixas = []
        if self.opening.sill > 0:
            faixas.append((0.0, self.opening.sill))
        if self.opening.head < self.height:
            faixas.append((self.opening.head, self.height))
        return faixas

    def passable(self) -> bool:
        return self.opening is not None and self.opening.kind == "door"


def _subtract(livres: list[tuple[float, float]], corte: tuple[float, float]) -> list[tuple[float, float]]:
    """Remove o intervalo 'corte' de uma lista de intervalos."""
    out: list[tuple[float, float]] = []
    for a, b in livres:
        if corte[1] <= a or corte[0] >= b:
            out.append((a, b))
            continue
        if corte[0] > a:
            out.append((a, corte[0]))
        if corte[1] < b:
            out.append((corte[1], b))
    return out


class WallSet:
    """Todas as paredes da casa."""

    def __init__(self) -> None:
        self.walls: list[Wall] = []

    def __iter__(self):
        return iter(self.walls)

    def __len__(self) -> int:
        return len(self.walls)

    def add_run(self, axis: str, line: float, start: float, end: float, *, z: float = 0.0,
                **style) -> list[Wall]:
        """Adiciona uma parede. Partes que já existem são aproveitadas (paredes compartilhadas)."""
        livres = [(start, end)]
        for w in self.walls:
            if w.axis == axis and w.line == line and abs(w.z - z) < 1e-9:
                livres = _subtract(livres, (w.start, w.end))
        novas = [Wall(axis, line, a, b, z=z, **style) for a, b in livres if b - a > 1e-9]
        self.walls.extend(novas)
        return novas

    def hit_test(self, x: float, y: float, *, z: float = 0.0, tol: float = 0.15) -> Wall | None:
        """A posição do clique (x, y) cai sobre alguma parede deste andar?"""
        for w in self.walls:
            if abs(w.z - z) < 1e-9 and w.contains(x, y, tol):
                return w
        return None

    def insert_opening(self, x: float, y: float, kind: str, *, width: float = 1.0,
                       z: float = 0.0) -> Wall | None:
        """
        Auto-snapping: se o clique cai numa parede, divide-a em até 3 trechos
        (esquerda | vão | direita) e abre o vão encaixado na grade. Devolve o trecho do vão.
        """
        if kind not in OPENING_PRESETS:
            raise ValueError(f"tipo de vão desconhecido: {kind}")
        wall = self.hit_test(x, y, z=z)
        if wall is None:
            return None
        sill, head = OPENING_PRESETS[kind]
        novo = Opening(kind, sill, head)
        idx = next(i for i, w in enumerate(self.walls) if w is wall)
        if wall.opening is not None:                 # já é um vão: troca o tipo (janela <-> porta)
            if wall.opening.kind == kind:
                return None
            wall.opening = novo
            return wall
        if wall.length < width - 1e-9:
            return None
        along = x if wall.axis == "x" else y
        inicio = round((along - width / 2) / TILE_M) * TILE_M              # bordas do vão na grade
        inicio = min(max(inicio, wall.start), wall.end - width)            # cabe dentro da parede
        fim = inicio + width
        partes: list[Wall] = []
        if inicio - wall.start > 1e-9:
            partes.append(replace(wall, end=inicio))
        vao = replace(wall, start=inicio, end=fim, opening=novo)
        partes.append(vao)
        if wall.end - fim > 1e-9:
            partes.append(replace(wall, start=fim))
        self.walls[idx:idx + 1] = partes
        return vao

    def remove_opening(self, x: float, y: float, *, z: float = 0.0) -> bool:
        """Fecha o vão sob o clique e reúne os trechos vizinhos de volta numa parede só."""
        wall = self.hit_test(x, y, z=z)
        if wall is None or wall.opening is None:
            return False
        wall.opening = None
        self.normalize()
        return True

    def normalize(self) -> None:
        """Junta trechos lisos que se encostam e têm o mesmo acabamento."""
        grupos: defaultdict[tuple, list[Wall]] = defaultdict(list)
        for w in self.walls:
            grupos[(w.axis, w.line, w.z, w.height, w.texture, w.color, w.opening)].append(w)
        resultado: list[Wall] = []
        for chave, ws in grupos.items():
            ws.sort(key=lambda w: w.start)
            atual = ws[0]
            for w in ws[1:]:
                if chave[-1] is None and abs(w.start - atual.end) < 1e-9:
                    atual = replace(atual, end=w.end)
                else:
                    resultado.append(atual)
                    atual = w
            resultado.append(atual)
        self.walls = sorted(resultado, key=lambda w: (w.z, w.axis, w.line, w.start))


# ---- 3.3 A grade, cômodos e mobília -----------------------------------------------
@dataclass(slots=True)
class GridCell:
    floor: str | None = None        # "textura:cor" do piso, ou None se não há piso
    room_id: int | None = None
    furniture: int | None = None    # id da instância de móvel que ocupa a célula


@dataclass(slots=True)
class Room:
    id: int
    origin: Cell
    width: int
    height: int
    z: int
    kind: str | None = None


class Grid:
    """Grade 3D: grid[x][y][z] devolve a GridCell. As paredes ficam nas bordas (WallSet)."""

    def __init__(self, nx: int, ny: int, nz: int = 1) -> None:
        self.nx, self.ny, self.nz = nx, ny, nz
        self._cells = [[[GridCell() for _ in range(nz)] for _ in range(ny)] for _ in range(nx)]
        self.walls = WallSet()
        self.rooms: dict[int, Room] = {}
        self.furniture: dict[int, tuple[FurnitureItem, tuple[int, int, int], int]] = {}
        self._next_room = 1
        self._next_furniture = 1

    def __getitem__(self, x: int) -> list[list[GridCell]]:
        return self._cells[x]

    def in_bounds(self, x: int, y: int, z: int = 0) -> bool:
        return 0 <= x < self.nx and 0 <= y < self.ny and 0 <= z < self.nz

    # -- instanciação simplificada ------------------------------------------------
    def build_room(self, start_pos: tuple[int, ...], width: int, height: int, *,
                   floor: tuple[str, str] = ("wood_planks", "oak"),
                   wall: tuple[str, str] = ("matte_paint", "white"),
                   room_type: str | None = None) -> Room:
        """
        Cria sozinho as 4 paredes perimetrais e o piso de um cômodo.
        start_pos = (x, y) ou (x, y, z): canto da célula inicial; width/height em células.
        Paredes que já existem (cômodo vizinho) são compartilhadas, como no The Sims.
        """
        x0, y0 = start_pos[0], start_pos[1]
        z = start_pos[2] if len(start_pos) > 2 else 0
        if width < 1 or height < 1:
            raise ValueError("width e height precisam ser >= 1")
        if not (self.in_bounds(x0, y0, z) and self.in_bounds(x0 + width - 1, y0 + height - 1, z)):
            raise ValueError("o cômodo não cabe na grade")
        z_m = z * STORY_HEIGHT
        piso = f"{floor[0]}:{floor[1]}"
        room = Room(self._next_room, (x0, y0), width, height, z, room_type)
        self._next_room += 1
        for x in range(x0, x0 + width):
            for y in range(y0, y0 + height):
                cell = self[x][y][z]
                cell.floor, cell.room_id = piso, room.id
        estilo = dict(texture=wall[0], color=wall[1])
        self.walls.add_run("x", y0, x0, x0 + width, z=z_m, **estilo)
        self.walls.add_run("x", y0 + height, x0, x0 + width, z=z_m, **estilo)
        self.walls.add_run("y", x0, y0, y0 + height, z=z_m, **estilo)
        self.walls.add_run("y", x0 + width, y0, y0 + height, z=z_m, **estilo)
        self.rooms[room.id] = room
        return room

    # -- mobília (liga o catálogo à grade) ------------------------------------------
    def place_furniture(self, item: FurnitureItem, x: int, y: int, z: int = 0,
                        rotation: int = 0) -> int | None:
        """Coloca o móvel se todas as células tiverem piso, estiverem livres e sem parede no meio."""
        w, l = item.footprint(rotation)
        cells = [(x + i, y + j) for i in range(w) for j in range(l)]
        for cx, cy in cells:
            if not self.in_bounds(cx, cy, z):
                return None
            c = self[cx][cy][z]
            if c.floor is None or c.furniture is not None:
                return None
        if self._crosses_wall(x, y, x + w, y + l, z * STORY_HEIGHT):
            return None
        fid = self._next_furniture
        self._next_furniture += 1
        for cx, cy in cells:
            self[cx][cy][z].furniture = fid
        self.furniture[fid] = (item, (x, y, z), rotation)
        return fid

    def remove_furniture(self, furniture_id: int) -> bool:
        data = self.furniture.pop(furniture_id, None)
        if data is None:
            return False
        item, (x, y, z), rot = data
        w, l = item.footprint(rot)
        for i in range(w):
            for j in range(l):
                self[x + i][y + j][z].furniture = None
        return True

    def _crosses_wall(self, x0: int, y0: int, x1: int, y1: int, z_m: float) -> bool:
        for w in self.walls:
            if abs(w.z - z_m) > 1e-9:
                continue
            if w.axis == "x" and y0 < w.line < y1 and w.start < x1 and w.end > x0:
                return True
            if w.axis == "y" and x0 < w.line < x1 and w.start < y1 and w.end > y0:
                return True
        return False

    # -- integração com o visualizador_lume.py -------------------------------------
    def to_scene_specs(self) -> list[dict]:
        """Converte a grade nos 'specs' (dicts) que o visualizador sabe montar."""
        specs: list[dict] = []
        for x in range(self.nx):
            for y in range(self.ny):
                for z in range(self.nz):
                    piso = self[x][y][z].floor
                    if piso:
                        tex = piso.split(":")[0]
                        specs.append(dict(tipo="piso", i=x, j=y, z=z * STORY_HEIGHT,
                                          mat=SCRIPT_MATERIAL.get(tex, "madeira")))
        for w in self.walls:
            var = {None: "lisa", "door": "porta", "window": "janela"}[w.opening.kind if w.opening else None]
            mat = "tijolo" if w.texture == "brick" else "branca"
            for a in range(int(round(w.start)), int(round(w.end))):
                specs.append(dict(tipo="parede", eixo=w.axis, a=a, b=int(round(w.line)), z=w.z,
                                  mat=mat, var=var))
        for item, (x, y, z), rot in self.furniture.values():
            if item.model_kind:
                w, l = item.footprint(rot)
                specs.append(dict(tipo="movel", kind=item.model_kind, x=x + w / 2, y=y + l / 2,
                                  z=z * STORY_HEIGHT, rot=rot // 90))
        return specs


# ============================================================================
# 4. TELHADO: de onde vem a altura certa
# ============================================================================
@dataclass(frozen=True, slots=True)
class Rect:
    x0: float
    x1: float
    y0: float
    y1: float


def story_floor_z(level: int) -> float:
    """Altura do TOPO do piso do andar `level` (0 = térreo): level * (parede + laje)."""
    return level * STORY_HEIGHT


def roof_base_z(top_level: int, *, has_ceiling_slab: bool = True, pitch_tan: float = ROOF_PITCH_TAN,
                wall_thickness: float = WALL_THICKNESS) -> float:
    """
    Altura do beiral (base do telhado) sobre o último andar (top_level: 0 = só o térreo).

      com laje de cobertura : topo da laje = story_floor_z(top_level + 1)
      sem laje              : topo das paredes + folga, porque a face externa da parede fica
                              wall_thickness/2 *antes* da linha do beiral, onde a face de baixo do
                              telhado já desceu pitch_tan * wall_thickness/2.
    """
    if has_ceiling_slab:
        return story_floor_z(top_level + 1)
    return story_floor_z(top_level) + WALL_HEIGHT + pitch_tan * wall_thickness / 2


def roof_clearance(base_z: float, wall_top: float, *, pitch_tan: float = ROOF_PITCH_TAN,
                   wall_thickness: float = WALL_THICKNESS) -> float:
    """
    Folga entre a face de baixo do telhado e o topo da parede, na face externa dela.
    A face de baixo é z(l) = base_z + pitch_tan * (l - l0); em l = l0 - espessura/2 vale
    base_z - pitch_tan * espessura/2. Folga < 0 significa que o telhado ATRAVESSA a parede.
    """
    return base_z - pitch_tan * wall_thickness / 2 - wall_top


def detect_roof_base_z(walls: Iterable[Wall], slab_tops: Iterable[float], footprint: Rect, *,
                       fallback: float, pitch_tan: float = ROOF_PITCH_TAN) -> float:
    """
    Faz o telhado "herdar" a altura da estrutura que está embaixo dele (sem fórmula fixa):
      1. topo da parede mais alta dentro do retângulo;
      2. se há uma laje de cobertura no topo (ou acima) das paredes, o beiral assenta nela;
      3. senão, topo das paredes + folga. Sem paredes: usa `fallback` (o plano de construção).
    """
    tops = []
    for w in walls:
        if w.height < WALL_HEIGHT - 1e-9:                 # muros e guarda-corpos não sustentam telhado
            continue
        if w.axis == "x":
            dentro = (footprint.x0 - 1e-6 <= w.start and w.end <= footprint.x1 + 1e-6
                      and footprint.y0 - 0.05 <= w.line <= footprint.y1 + 0.05)
        else:
            dentro = (footprint.y0 - 1e-6 <= w.start and w.end <= footprint.y1 + 1e-6
                      and footprint.x0 - 0.05 <= w.line <= footprint.x1 + 0.05)
        if dentro:
            tops.append(w.z + w.height)
    if not tops:
        return fallback
    wall_top = max(tops)
    lajes = [z for z in slab_tops if z >= wall_top - 1e-6]
    if lajes:
        return max(lajes)
    return wall_top + pitch_tan * WALL_THICKNESS / 2


@dataclass(frozen=True, slots=True)
class GableRoof:
    """Geometria de um telhado de duas águas, em coordenadas (l, z) do corte transversal."""
    ridge_axis: str                       # eixo ao longo do qual corre a cumeeira
    along: tuple[float, float]            # início/fim ao longo da cumeeira (com beiral)
    panel_a: tuple[Vec2, ...]             # polígono (l, z) da água do lado baixo-esquerdo
    panel_b: tuple[Vec2, ...]
    gable: tuple[Vec2, ...]               # triângulo da empena
    ridge_z: float                        # altura da cumeeira (face de baixo)

    def underside_z(self, l: float, l0: float, l1: float, base_z: float, k: float) -> float:
        meio = (l0 + l1) / 2
        return base_z + k * ((l - l0) if l <= meio else (l1 - l))


def gable_roof(footprint: Rect, base_z: float, *, ridge_axis: str = "auto", pitch_tan: float = ROOF_PITCH_TAN,
               overhang: float = 0.5, thickness: float = 0.2) -> GableRoof:
    """
    Telhado de duas águas assentado em base_z. A face de baixo passa por (borda, base_z) e sobe
    com inclinação pitch_tan até a cumeeira; o beiral é o prolongamento da mesma reta, por isso
    desce overhang * pitch_tan abaixo de base_z FORA da casa (nunca dentro das paredes).
    """
    wx, wy = footprint.x1 - footprint.x0, footprint.y1 - footprint.y0
    if ridge_axis == "auto":
        ridge_axis = "x" if wx >= wy else "y"
    if ridge_axis == "x":
        l0, l1, c0, c1 = footprint.y0, footprint.y1, footprint.x0, footprint.x1
    else:
        l0, l1, c0, c1 = footprint.x0, footprint.x1, footprint.y0, footprint.y1
    meio, k, ov, tv = (l0 + l1) / 2, pitch_tan, overhang, thickness
    h = (l1 - l0) / 2 * k
    eave = base_z - ov * k
    return GableRoof(
        ridge_axis=ridge_axis,
        along=(c0 - ov, c1 + ov),
        panel_a=((l0 - ov, eave), (meio, base_z + h), (meio, base_z + h + tv), (l0 - ov, eave + tv)),
        panel_b=((meio, base_z + h), (l1 + ov, eave), (l1 + ov, eave + tv), (meio, base_z + h + tv)),
        gable=((l0, base_z), (l1, base_z), (meio, base_z + h)),
        ridge_z=base_z + h,
    )


# ============================================================================
# Demonstração / autoteste
# ============================================================================
def _demo() -> None:
    cat = Catalog()
    print(f"Catálogo: {len(cat)} itens")
    print("  cozinha :", [i.name for i in cat.by_room["kitchen"]])
    print("  conforto:", [i.name for i in cat.by_function["comfort"]])
    print("  banheiro até R$ 700:", [i.name for i in cat.search(room="bathroom", max_cost=700)])
    print("  cama de casal 90 graus ocupa:", cat.get("bed_double").footprint(90), "células")
    print("  carvalho =", hex_for("floors", "wood_planks", "oak"), "->", hex_to_rgb01("#C9A06B"))

    set_projector(OrthoProjector(tile_px=32, origin_px=(100, 50)))
    print("snap_to_grid(250, 120) =", snap_to_grid(250, 120))

    g = Grid(12, 10, 2)
    sala = g.build_room((1, 1), 5, 4, room_type="living_room")
    quarto = g.build_room((6, 1), 3, 4, floor=("carpet", "beige"), room_type="bedroom")
    print(f"cômodos: {len(g.rooms)} | trechos de parede: {len(g.walls)} (a parede x=6 é compartilhada)")
    vao = g.walls.insert_opening(3.4, 1.0, "door")           # clique na parede de baixo da sala
    jan = g.walls.insert_opening(1.0, 2.6, "window")         # clique na parede da esquerda
    print("porta:", (vao.start, vao.end) if vao else None, "| janela:", (jan.start, jan.end) if jan else None,
          "| trechos agora:", len(g.walls), "| faixas sólidas da porta:", vao.solid_ranges() if vao else None)
    sofa = g.place_furniture(cat.get("sofa"), 2, 3)
    print("sofá colocado:", sofa, "| repetir no mesmo lugar:", g.place_furniture(cat.get("sofa"), 2, 3))

    print("\nTelhado - de onde vem a altura certa (2 andares, parede 3,0 m + laje 0,2 m):")
    errada = 2 * WALL_HEIGHT
    certa = roof_base_z(top_level=1)
    topo_paredes = story_floor_z(1) + WALL_HEIGHT
    print(f"  fórmula 'level * WALL_HEIGHT' = {errada:.2f} m -> folga {roof_clearance(errada, topo_paredes):+.3f} m (atravessa a parede)")
    print(f"  roof_base_z(top_level=1)      = {certa:.2f} m -> folga {roof_clearance(certa, topo_paredes):+.3f} m (assenta na laje)")


if __name__ == "__main__":
    _demo()
