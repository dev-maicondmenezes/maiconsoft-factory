#!/usr/bin/env python3
"""Renderer de arte ASCII dinâmico com fonte embutida e degradê vertical.

Suporta A-Z, 0-9, hífen e espaço com fonte ANSI Shadow de 6 linhas.
Aplica degradê vertical verde-amarelo-azul da bandeira nacional e sem ©.
Possui fallback para texto simples caso caracteres incompatíveis sejam informados.
"""

import argparse
import sys
import unicodedata

# 6 linhas de altura para cada glifo
GLYPHS: dict[str, list[str]] = {
    "A": [" █████╗ ", "██╔══██╗", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"],
    "B": ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██████╔╝", "╚═════╝ "],
    "C": [" ██████╗", "██╔════╝", "██║     ", "██║     ", "╚██████╗", " ╚═════╝"],
    "D": ["██████╗ ", "██╔══██╗", "██║  ██║", "██║  ██║", "██████╔╝", "╚═════╝ "],
    "E": ["███████╗", "██╔════╝", "█████╗  ", "██╔══╝  ", "███████╗", "╚══════╝"],
    "F": ["███████╗", "██╔════╝", "█████╗  ", "██╔══╝  ", "██║     ", "╚═╝     "],
    "G": [" ██████╗ ", "██╔════╝ ", "██║  ███╗", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    "H": ["██╗  ██╗", "██║  ██║", "███████║", "██╔══██║", "██║  ██║", "╚═╝  ╚═╝"],
    "I": ["██╗", "██║", "██║", "██║", "██║", "╚═╝"],
    "J": ["     ██╗", "     ██║", "     ██║", "██   ██║", "╚█████╔╝", " ╚════╝ "],
    "K": ["██╗  ██╗", "██║ ██╔╝", "█████═╝ ", "██╔═██╗ ", "██║ ╚██╗", "╚═╝  ╚═╝"],
    "L": ["██╗     ", "██║     ", "██║     ", "██║     ", "███████╗", "╚══════╝"],
    "M": ["███╗   ███╗", "████╗ ████║", "██╔████╔██║", "██║╚██╔╝██║", "██║ ╚═╝ ██║", "╚═╝     ╚═╝"],
    "N": ["███╗  ██╗", "████╗ ██║", "██╔██╗██║", "██║╚████║", "██║ ╚═██║", "╚═╝   ╚═╝"],
    "O": [" ██████╗ ", "██╔═══██╗", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    "P": ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔═══╝ ", "██║     ", "╚═╝     "],
    "Q": [" ██████╗ ", "██╔═══██╗", "██║   ██║", "██║ █╗██║", "╚██████╔╝", " ╚═╝╚═╝  "],
    "R": ["██████╗ ", "██╔══██╗", "██████╔╝", "██╔══██╗", "██║  ██║", "╚═╝  ╚═╝"],
    "S": ["███████╗", "██╔════╝", "███████╗", "╚════██║", "███████║", "╚══════╝"],
    "T": ["████████╗", "╚══██╔══╝", "   ██║   ", "   ██║   ", "   ██║   ", "   ╚═╝   "],
    "U": ["██╗   ██╗", "██║   ██║", "██║   ██║", "██║   ██║", "╚██████╔╝", " ╚═════╝ "],
    "V": ["██╗   ██╗", "██║   ██║", "██║   ██║", "╚██╗ ██╔╝", " ╚████╔╝ ", "  ╚═══╝  "],
    "W": ["██╗    ██╗", "██║    ██║", "██║ █╗ ██║", "██║███╗██║", "╚███╔███╔╝", " ╚══╝╚══╝ "],
    "X": ["██╗  ██╗", "╚██╗██╔╝", " ╚███╔╝ ", " ██╔██╗ ", "██╔╝ ██╗", "╚═╝  ╚═╝"],
    "Y": ["██╗   ██╗", "╚██╗ ██╔╝", " ╚████╔╝ ", "  ╚██╔╝  ", "   ██║   ", "   ╚═╝   "],
    "Z": ["███████╗", "╚══███╔╝", "  ███╔╝ ", " ███╔╝  ", "███████╗", "╚══════╝"],
    "0": [" ██████╗ ", "██╔═████╗", "██║██╔██║", "████╔╝██║", "╚██████╔╝", " ╚═════╝ "],
    "1": [" ██╗", "███║", "╚██║", " ██║", " ██║", " ╚═╝"],
    "2": ["██████╗ ", "╚════██╗", " █████╔╝", "██╔═══╝ ", "███████╗", "╚══════╝"],
    "3": ["██████╗ ", "╚════██╗", " █████╔╝", " ╚═══██╗", "██████╔╝", "╚═════╝ "],
    "4": ["██╗  ██╗", "██║  ██║", "███████║", "╚════██║", "     ██║", "     ╚═╝"],
    "5": ["███████╗", "██╔════╝", "███████╗", "╚════██║", "███████║", "╚══════╝"],
    "6": [" ██████╗ ", "██╔════╝ ", "███████╗ ", "██╔═══██╗", "╚██████╔╝", " ╚═════╝ "],
    "7": ["████████╗", "╚════██╔╝", "    ██╔╝ ", "   ██╔╝  ", "   ██║   ", "   ╚═╝   "],
    "8": [" ██████╗ ", "██╔═══██╗", "╚██████╔╝", "██╔═══██╗", "╚██████╔╝", " ╚═════╝ "],
    "9": [" ██████╗ ", "██╔═══██╗", "╚███████║", " ╚═══██║ ", " ██████╔╝", " ╚═════╝ "],
    "-": ["        ", "        ", "███████╗", "╚══════╝", "        ", "        "],
    " ": ["   ", "   ", "   ", "   ", "   ", "   "],
}

# Cores RGB da bandeira aplicadas verticalmente (topo: branco -> meio: verde/amarelo -> base: azul)
BR_COLORS: list[tuple[int, int, int]] = [
    (255, 255, 255),  # Branco
    (255, 223, 0),    # Amarelo
    (128, 190, 35),   # Amarelo-Verde
    (0, 156, 59),     # Verde
    (0, 39, 118),     # Azul
]


def apply_vertical_gradient(lines: list[str]) -> list[str]:
    """Aplica o degradê vertical ANSI truecolor linha a linha."""
    visible = len(lines)
    while visible > 0 and not lines[visible - 1].strip():
        visible -= 1

    if visible == 0:
        return lines

    result: list[str] = []
    for i, line in enumerate(lines):
        if i >= visible:
            result.append(line)
            continue
        idx = 0 if visible <= 1 else int(i * (len(BR_COLORS) - 1) / (visible - 1))
        r, g, b = BR_COLORS[idx]
        result.append(f"\033[38;2;{r};{g};{b}m{line}\033[0m")
    return result


def render_ascii_logo(text: str = "Dev Factory", gradient: bool = True) -> str:
    """Renderiza a string informada em arte ASCII com ou sem degradê.

    Normaliza acentos para ASCII equivalente e converte para maiúsculas.
    Fallback para texto simples se houver caracteres não suportados na fonte.
    """
    if not text or not text.strip():
        text = "DEV FACTORY"

    # Substitui underscores por hífen
    prepared = text.replace("_", "-")
    # Decompõe acentos (ex: Á -> A + tilde)
    normalized = unicodedata.normalize("NFKD", prepared)
    # Remove marcas diacríticas (acentos)
    without_accents = "".join(c for c in normalized if not unicodedata.combining(c)).upper()

    # Verifica se todos os caracteres estão disponíveis na fonte
    can_render = bool(without_accents.strip()) and all(ch in GLYPHS for ch in without_accents)

    if not can_render:
        # Fallback para faixa de texto limpa
        clean_text = text.strip().upper()
        line_len = max(len(clean_text) + 8, 30)
        border = "=" * line_len
        plain_lines = [
            border,
            clean_text.center(line_len),
            border,
        ]
        if gradient:
            return "\n".join(apply_vertical_gradient(plain_lines))
        return "\n".join(plain_lines)

    # Constrói as 6 linhas da logo
    lines = ["", "", "", "", "", ""]
    for ch in without_accents:
        g = GLYPHS[ch]
        for i in range(6):
            lines[i] += g[i] + " "

    # Remove espaços à direita
    trimmed = [line.rstrip() for line in lines]

    if gradient:
        return "\n".join(apply_vertical_gradient(trimmed))
    return "\n".join(trimmed)


def main() -> int:
    parser = argparse.ArgumentParser(description="Renderer de logo ASCII com fonte embutida e gradiente.")
    parser.add_argument("text", nargs="?", default="Dev Factory", help="Texto para renderizar (padrão: Dev Factory)")
    parser.add_argument("--plain", "--no-gradient", action="store_true", help="Desativa o degradê de cores ANSI")
    parser.add_argument("--subtitle", help="Subtítulo opcional exibido abaixo da logo")

    args = parser.parse_args()

    use_gradient = not args.plain
    rendered = render_ascii_logo(args.text, gradient=use_gradient)
    print(rendered)

    if args.subtitle:
        print(f"\n   {args.subtitle}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
