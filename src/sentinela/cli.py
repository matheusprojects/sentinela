"""Linha de comando do Sentinela. Os comandos chegam fase a fase (ver docs/arquitetura.md, seção 16)."""

import logging
import sys

from sentinela import __version__

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Ponto de entrada do comando `sentinela`. Por enquanto só mostra a versão."""
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in ("--version", "-V"):
        sys.stdout.write(f"sentinela {__version__}\n")
        return 0
    sys.stdout.write("sentinela: ainda sem comandos (fase 0). Use --version.\n")
    return 0
