"""Testes do cenário em YAML: o exemplo carrega e cada erro vem com o campo e o motivo."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from sentinela.adapters.sim.scenario_file import load_scenario
from sentinela.simulator.scenario import Scenario, ScenarioError, parse_scenario

EXEMPLO = Path(__file__).resolve().parents[2] / "scenarios" / "fixo-basico.yaml"
LOJA = {"web", "catalogo", "checkout", "pagamentos", "banco", "recomendacoes"}


@pytest.fixture
def dados() -> dict[str, Any]:
    """O cenário de exemplo como dicionário, para cada teste estragar um pedaço."""
    loaded: dict[str, Any] = yaml.safe_load(EXEMPLO.read_text(encoding="utf-8"))
    return loaded


def parse(data: dict[str, Any]) -> Scenario:
    return parse_scenario(yaml.safe_dump(data, allow_unicode=True), source="teste.yaml")


def servico(data: dict[str, Any], nome: str) -> dict[str, Any]:
    found: dict[str, Any] = next(s for s in data["services"] if s["name"] == nome)
    return found


# ---------------------------------------------------------------- carga do exemplo


def test_exemplo_carrega_a_loja_completa() -> None:
    scenario = load_scenario(EXEMPLO)
    assert scenario.name == "fixo-basico"
    assert {s.name for s in scenario.services} == LOJA
    assert [r.name for r in scenario.regions] == ["sa-east", "us-east"]
    assert scenario.primary_region == "sa-east"
    assert scenario.seed == 7
    assert scenario.duration_ticks == 480


def test_exemplo_tem_dependencias_da_arquitetura() -> None:
    services = load_scenario(EXEMPLO).services_by_name
    assert {d.service for d in services["web"].depends_on} == {"catalogo", "checkout", "recomendacoes"}
    assert {d.service for d in services["checkout"].depends_on} == {"pagamentos", "banco"}
    assert {d.service for d in services["catalogo"].depends_on} == {"banco"}
    assert not services["recomendacoes"].essential


def test_exemplo_cabe_no_orcamento_com_as_replicas_iniciais() -> None:
    scenario = load_scenario(EXEMPLO)
    cost_per_hour = sum(s.replicas * s.cost_cent_per_replica_hour for s in scenario.services)
    hours = scenario.duration_ticks // 60
    assert cost_per_hour * hours < scenario.budget.limit_cent


def test_carregar_duas_vezes_da_o_mesmo_cenario() -> None:
    assert load_scenario(EXEMPLO) == load_scenario(str(EXEMPLO))


def test_cenario_e_imutavel() -> None:
    scenario = load_scenario(EXEMPLO)
    with pytest.raises(ValueError, match="frozen"):
        scenario.seed = 8  # type: ignore[misc]


def test_duracao_padrao_e_480_ticks(dados: dict[str, Any]) -> None:
    del dados["duration_ticks"]
    del dados["traffic"]["curve"][-1]
    assert parse(dados).duration_ticks == 480


# ---------------------------------------------------------------- erros claros


def test_arquivo_inexistente(tmp_path: Path) -> None:
    with pytest.raises(ScenarioError, match="não foi possível ler"):
        load_scenario(tmp_path / "nao-existe.yaml")


def test_yaml_malformado() -> None:
    with pytest.raises(ScenarioError, match="YAML inválido"):
        parse_scenario("name: [sem fechar", source="ruim.yaml")


def test_yaml_que_nao_e_mapeamento() -> None:
    with pytest.raises(ScenarioError, match="mapeamento"):
        parse_scenario("- uma\n- lista\n")


def test_campo_faltando_diz_qual(dados: dict[str, Any]) -> None:
    del servico(dados, "checkout")["min_replicas"]
    with pytest.raises(ScenarioError, match=r"services\.checkout\.min_replicas: campo obrigatório faltando"):
        parse(dados)


def test_secao_faltando_diz_qual(dados: dict[str, Any]) -> None:
    del dados["budget"]
    with pytest.raises(ScenarioError, match=r"budget: campo obrigatório faltando"):
        parse(dados)


def test_unidade_errada_no_nome_do_campo(dados: dict[str, Any]) -> None:
    web = servico(dados, "web")
    web["base_latency_s"] = web.pop("base_latency_ms")
    with pytest.raises(ScenarioError) as exc:
        parse(dados)
    message = str(exc.value)
    assert "services.web.base_latency_s: campo desconhecido" in message
    assert "services.web.base_latency_ms: campo obrigatório faltando" in message


@pytest.mark.parametrize("value", [0.5, "40", True])
def test_valor_nao_inteiro_e_recusado(dados: dict[str, Any], value: object) -> None:
    servico(dados, "catalogo")["base_latency_ms"] = value
    with pytest.raises(ScenarioError, match=r"services\.catalogo\.base_latency_ms: precisa ser um número inteiro"):
        parse(dados)


def test_mensagem_comeca_pelo_arquivo_e_conta_os_problemas(dados: dict[str, Any]) -> None:
    del dados["seed"]
    dados["budget"]["limit_cent"] = 1.5
    with pytest.raises(ScenarioError, match=r"^teste\.yaml: cenário inválido \(2 problema\(s\)\)"):
        parse(dados)


def test_versao_sem_aspas_vira_numero_e_e_recusada(dados: dict[str, Any]) -> None:
    servico(dados, "banco")["version"] = 15.4
    with pytest.raises(ScenarioError, match=r"services\.banco\.version: precisa ser texto"):
        parse(dados)


def test_pontos_base_acima_de_100_por_cento(dados: dict[str, Any]) -> None:
    servico(dados, "web")["slo"]["availability_target_bp"] = 10_001
    with pytest.raises(ScenarioError, match=r"services\.web\.slo\.availability_target_bp"):
        parse(dados)


def test_papel_de_regiao_desconhecido(dados: dict[str, Any]) -> None:
    dados["regions"][1]["role"] = "backup"
    with pytest.raises(ScenarioError, match=r"regions\.us-east\.role: valor não permitido"):
        parse(dados)


# ---------------------------------------------------------------- coerência entre seções


def test_replicas_iniciais_fora_dos_limites(dados: dict[str, Any]) -> None:
    servico(dados, "banco")["replicas"] = 2
    with pytest.raises(ScenarioError, match="réplicas iniciais fora dos limites"):
        parse(dados)


def test_precisa_de_exatamente_uma_regiao_principal(dados: dict[str, Any]) -> None:
    dados["regions"][1]["role"] = "primary"
    with pytest.raises(ScenarioError, match="exatamente 1 região 'primary', há 2"):
        parse(dados)


def test_nome_de_servico_repetido(dados: dict[str, Any]) -> None:
    servico(dados, "recomendacoes")["name"] = "web"
    with pytest.raises(ScenarioError, match="services: nome repetido 'web'"):
        parse(dados)


def test_regiao_desconhecida(dados: dict[str, Any]) -> None:
    servico(dados, "checkout")["region"] = "eu-west"
    with pytest.raises(ScenarioError, match=r"services\.checkout\.region: região desconhecida 'eu-west'"):
        parse(dados)


def test_dependencia_desconhecida(dados: dict[str, Any]) -> None:
    servico(dados, "checkout")["depends_on"].append({"service": "fretes", "call_ratio_bp": 10_000})
    with pytest.raises(ScenarioError, match="serviço desconhecido 'fretes'"):
        parse(dados)


def test_dependencia_de_si_mesmo(dados: dict[str, Any]) -> None:
    servico(dados, "banco")["depends_on"] = [{"service": "banco", "call_ratio_bp": 100}]
    with pytest.raises(ScenarioError, match="'banco' depende de si mesmo"):
        parse(dados)


def test_dependencia_repetida(dados: dict[str, Any]) -> None:
    servico(dados, "catalogo")["depends_on"].append({"service": "banco", "call_ratio_bp": 100})
    with pytest.raises(ScenarioError, match="dependência repetida em 'catalogo'"):
        parse(dados)


def test_dependencia_circular(dados: dict[str, Any]) -> None:
    servico(dados, "banco")["depends_on"] = [{"service": "web", "call_ratio_bp": 100}]
    with pytest.raises(ScenarioError, match=r"dependência circular .*banco -> web"):
        parse(dados)


def test_servico_de_entrada_desconhecido(dados: dict[str, Any]) -> None:
    dados["traffic"]["entry_service"] = "api"
    with pytest.raises(ScenarioError, match=r"traffic\.entry_service: serviço desconhecido 'api'"):
        parse(dados)


def test_curva_precisa_comecar_no_tick_zero(dados: dict[str, Any]) -> None:
    dados["traffic"]["curve"][0]["tick"] = 5
    with pytest.raises(ScenarioError, match="começar no tick 0"):
        parse(dados)


def test_curva_com_ticks_fora_de_ordem(dados: dict[str, Any]) -> None:
    dados["traffic"]["curve"][2]["tick"] = 100
    with pytest.raises(ScenarioError, match="estritamente crescentes"):
        parse(dados)


def test_curva_passando_do_fim_da_rodada(dados: dict[str, Any]) -> None:
    dados["duration_ticks"] = 240
    with pytest.raises(ScenarioError, match="depois do fim"):
        parse(dados)
