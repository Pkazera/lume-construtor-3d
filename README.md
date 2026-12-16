# Lume Arquitetura - Construtor 3D

Programa em Python para construir uma casa em 3D de forma interativa, no estilo "modo construção" de jogos como The Sims. Foi desenvolvido como projeto final da disciplina de **Computação Gráfica**.

> Projeto desenvolvido por mim, do início ao fim: interface, catálogo de móveis, sistema de construção, telhados, texturas procedurais, câmera, iluminação e exportação de imagens.

## Funcionalidades

- **Dois modos:** construção (com grade no terreno) e visualização (só olhar)
- **Construção completa:** paredes, pisos, cômodos, janelas, portas, múltiplos andares, telhados de uma e duas águas, escadas, muros e piscina
- **Catálogo de móveis** com preços, organizado por categoria, cômodo ou função, e resumo de custo da casa
- **Paleta de materiais:** texturas (tijolo, madeira, azulejo, ardósia, etc.) e cores para paredes, pisos e telhados
- **Texturas procedurais:** geradas por código, sem arquivos de imagem
- **Ambiente:** ciclo de sol e lua, sombras, luzes internas à noite e portas animadas
- **Cortes e vistas:** corte da casa nos eixos X, Y e Z, vistas prontas (fachada, plantas, corte lateral)
- **Tour automático** pela Casa Modelo
- **Exportação de imagens** do projeto para relatório (tecla F12)
- **Salvar e carregar** o projeto em JSON, com desfazer (Z)

## Tecnologias

- Python 3.10+
- [PyVista](https://docs.pyvista.org/) (VTK) para renderização 3D
- NumPy
- Pillow

## Como executar

### Linux / macOS

```bash
git clone https://github.com/Pkazera/lume-construtor-3d.git
cd lume-construtor-3d
pip install -r requirements.txt
python3 visualizador_lume.py
```

### Windows

1. Instale o Python 3.10 ou mais novo
2. Dê dois cliques em `instalar_dependencias.bat` (só na primeira vez)
3. Dê dois cliques em `iniciar_lume.bat`

### Opções de linha de comando

| Opção | O que faz |
|---|---|
| `--casa` | Abre com a Casa Modelo pronta |
| `--tour` | Inicia o tour automático |
| `--construir` | Abre direto no modo construção |
| `--seguro` | Desativa texturas e sombras (útil em computadores mais fracos) |

Exemplo para apresentação: `python3 visualizador_lume.py --casa --tour`

## Controles principais

| Tecla | Ação |
|---|---|
| `B` | Alterna entre modo construção e visualização |
| `W A S D` | Move a câmera (Espaço sobe, Ctrl desce) |
| Botão direito + mouse | Olhar em volta |
| `PgUp` / `PgDn` | Sobe e desce de andar |
| `1` a `9` | Escolhe o item da barra |
| `E` | Abre o inventário |
| `G` | Gira o item |
| `Z` | Desfaz |
| `C` | Corte da casa |
| `H` / `N` / `T` | Sombras / hora / sol animado |
| `F7` | Casa Modelo |
| `P` | Tour automático |
| `F12` | Salva as imagens do relatório |
| `K` | Lista completa de comandos |

## Estrutura do projeto

```
visualizador_lume.py   # interface, câmera, renderização e eventos
modo_construcao.py     # catálogo de móveis, materiais, grade e lógica de telhado
requirements.txt       # dependências
LEIA-ME.txt            # instruções originais (Windows)
*.bat                  # atalhos para Windows
```

## Capturas de tela

**Fachada da Casa Modelo**

![Fachada](imagens/01_fachada.png)

**Interior: sala de estar**

![Interior da sala](imagens/07_interior_sala.png)

**Fachada à noite**

![Fachada à noite](imagens/08_noite_fachada.png)

## Autor

Paulo Kaique ([@Pkazera](https://github.com/Pkazera))
