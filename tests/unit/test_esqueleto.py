"""Testes da fase 0: o pacote existe, tem versão e a CLI responde."""

import pytest

import sentinela
from sentinela.cli import main


def test_pacote_tem_versao() -> None:
    assert sentinela.__version__


def test_cli_mostra_versao(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--version"]) == 0
    assert sentinela.__version__ in capsys.readouterr().out
