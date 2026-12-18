"""Leitura de cenários do disco. O simulador só recebe o texto (docs/arquitetura.md, seção 5)."""

from pathlib import Path

from sentinela.simulator.scenario import Scenario, ScenarioError, parse_scenario


def load_scenario(path: Path | str) -> Scenario:
    """Lê `path` (UTF-8) e devolve o cenário validado. Levanta `ScenarioError` se faltar o arquivo."""
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ScenarioError(f"{path}: não foi possível ler o cenário: {exc.strerror}") from exc
    return parse_scenario(text, source=str(path))
