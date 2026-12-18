"""Testes do motor do simulador (issue #2): ticks em fases fixas e determinismo pela semente."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from sentinela.adapters.sim.scenario_file import load_scenario
from sentinela.simulator.engine import Engine, StopReason
from sentinela.simulator.phases import Phase, Phases, TickContext, curve_rps, dependencies_first
from sentinela.simulator.scenario import TrafficPoint
from sentinela.simulator.state import EventCode, SimState, canonical_bytes
from tests.fabricas import loja

RAIZ = Path(__file__).resolve().parents[2]


def _rodada_inteira(seed: int) -> list[bytes]:
    motor = Engine.from_seed(loja(), seed)
    estados = [motor.state.to_bytes()]
    while not motor.finished:
        estados.append(motor.step().to_bytes())
    return estados


def test_mesma_semente_gera_o_mesmo_estado_byte_a_byte_em_todos_os_ticks() -> None:
    primeira = _rodada_inteira(seed=7)
    segunda = _rodada_inteira(seed=7)
    assert len(primeira) == 481
    assert primeira == segunda


def test_sementes_diferentes_geram_rodadas_diferentes() -> None:
    assert _rodada_inteira(seed=7)[-1] != _rodada_inteira(seed=8)[-1]


def test_mesma_semente_gera_os_mesmos_bytes_em_processos_diferentes() -> None:
    # Outro PYTHONHASHSEED muda a ordem de sets e dicts com str: o estado não pode depender disso.
    codigo = (
        "import hashlib; from sentinela.simulator.engine import Engine; from tests.fabricas import loja; "
        "m = Engine.from_seed(loja(), 7); m.advance(480); print(hashlib.sha256(m.state.to_bytes()).hexdigest())"
    )
    resumos = set()
    for hash_seed in ("0", "1", "12345"):
        env = {**os.environ, "PYTHONHASHSEED": hash_seed}
        saida = subprocess.run(  # noqa: S603 (comando fixo, sem entrada externa)
            [sys.executable, "-c", codigo], cwd=RAIZ, env=env, capture_output=True, text=True, check=True
        )
        resumos.add(saida.stdout.strip())
    motor = Engine.from_seed(loja(), 7)
    motor.advance(480)
    assert resumos == {hashlib.sha256(motor.state.to_bytes()).hexdigest()}


def test_sem_semente_usa_a_semente_do_cenario() -> None:
    a = Engine.from_seed(loja(seed=42))
    b = Engine.from_seed(loja(seed=1), seed=42)
    a.advance(30)
    b.advance(30)
    assert a.state.to_bytes() == b.state.to_bytes()


def test_avancar_em_pedacos_da_o_mesmo_estado_que_avancar_de_uma_vez() -> None:
    inteiro = Engine.from_seed(loja(), 7)
    inteiro.advance(480)
    pedacos = Engine.from_seed(loja(), 7)
    for tamanho in (1, 17, 100, 362):
        pedacos.advance(tamanho)
    assert pedacos.state.to_bytes() == inteiro.state.to_bytes()


def test_advance_para_no_maximo_de_ticks() -> None:
    relatorio = Engine.from_seed(loja(), 7).advance(25)
    assert (relatorio.start_tick, relatorio.end_tick, relatorio.ticks_advanced) == (0, 25, 25)
    assert relatorio.stop_reason is StopReason.MAX_TICKS


def test_advance_para_logo_depois_do_evento_pedido() -> None:
    motor = Engine.from_seed(loja(pico_rps=3_000), 7)
    relatorio = motor.advance(480, stop_on_events={EventCode.LATENCY_HIGH})
    assert relatorio.stop_reason is StopReason.EVENT
    ultimo = relatorio.events[-1]
    assert ultimo.code is EventCode.LATENCY_HIGH
    assert ultimo.tick == relatorio.end_tick - 1
    assert relatorio.end_tick < 240


def test_advance_ignora_eventos_que_nao_foram_pedidos() -> None:
    relatorio = Engine.from_seed(loja(pico_rps=3_000), 7).advance(480, stop_on_events={"OUTRO"})
    assert relatorio.stop_reason is StopReason.ROUND_END
    assert any(e.code is EventCode.LATENCY_HIGH for e in relatorio.events)


def test_advance_para_no_fim_da_rodada_e_depois_nao_anda_mais() -> None:
    motor = Engine.from_seed(loja(duration_ticks=50), 7)
    assert motor.advance(80).stop_reason is StopReason.ROUND_END
    assert motor.state.tick == 50
    depois = motor.advance(10)
    assert (depois.ticks_advanced, depois.stop_reason) == (0, StopReason.ROUND_END)
    with pytest.raises(RuntimeError):
        motor.step()


def test_advance_recusa_zero_ticks() -> None:
    with pytest.raises(ValueError, match="max_ticks"):
        Engine.from_seed(loja(), 7).advance(0)


def test_fases_rodam_sempre_na_ordem_fixa() -> None:
    chamadas: list[str] = []

    def marca(nome: str) -> Phase:
        def fase(state: SimState, ctx: TickContext) -> SimState:
            chamadas.append(nome)
            return state

        return fase

    nomes = ("traffic", "incidents", "capacity", "latency_and_errors", "propagation", "slo_and_cost", "events")
    motor = Engine.from_seed(loja(), 7, phases=Phases(**{n: marca(n) for n in nomes}))
    motor.advance(2)
    assert chamadas == list(nomes) * 2


def test_evento_so_e_anunciado_quando_o_sintoma_comeca() -> None:
    relatorio = Engine.from_seed(loja(pico_rps=3_000, noise_bp=0), 7).advance(480)
    chaves = [(e.code, e.service) for e in relatorio.events]
    # sem ruído o pico sobe e desce uma vez só: cada sintoma começa uma única vez
    assert len(chaves) == len(set(chaves))


def test_custo_soma_replica_minutos_sem_perder_centavo() -> None:
    motor = Engine.from_seed(loja(), 7)
    motor.advance(60)
    replicas = sum(s.replicas for s in loja().services)
    assert motor.state.cost_cent == replicas * 35
    assert motor.state.service("web").replica_minutes == 4 * 60


def test_trafego_desce_pelas_dependencias_pela_proporcao_de_chamadas() -> None:
    motor = Engine.from_seed(loja(noise_bp=0), 7)
    estado = motor.step()
    trafego = {s.name: s.traffic_rps for s in estado.services}
    assert trafego["web"] == 300
    assert trafego["catalogo"] == 240
    assert trafego["checkout"] == 45
    assert trafego["recomendacoes"] == 180
    assert trafego["pagamentos"] == 45
    assert trafego["banco"] == 240 + 45


def test_quem_chama_herda_a_latencia_da_dependencia_mais_lenta() -> None:
    estado = Engine.from_seed(loja(noise_bp=0), 7).step()
    # banco 10, catalogo 30+10, pagamentos 120, checkout 60+120, recomendacoes 80; web 40+180
    assert estado.service("checkout").latency_p95_ms == 180
    assert estado.service("web").latency_p95_ms == 220


def test_curva_de_trafego_interpola_em_linha_reta_e_mantem_o_ultimo_ponto() -> None:
    curva = (TrafficPoint(tick=0, rps=100), TrafficPoint(tick=10, rps=200), TrafficPoint(tick=20, rps=100))
    assert [curve_rps(curva, t) for t in (0, 5, 10, 15, 20, 99)] == [100, 150, 200, 150, 100, 100]


def test_ordem_das_dependencias_comeca_pelas_folhas() -> None:
    ordem = dependencies_first(loja().services)
    assert ordem.index("banco") < ordem.index("catalogo") < ordem.index("web")
    assert ordem.index("pagamentos") < ordem.index("checkout") < ordem.index("web")


def test_ciclo_de_dependencias_e_recusado() -> None:
    servicos = loja().services
    web = servicos[0]
    chama_web = web.depends_on[0].model_copy(update={"service": "web"})
    banco_que_chama_web = servicos[4].model_copy(update={"depends_on": (chama_web,)})
    with pytest.raises(ValueError, match="ciclo"):
        dependencies_first((web, servicos[1], servicos[2], servicos[3], banco_que_chama_web, servicos[5]))


def test_estado_nao_aceita_float() -> None:
    with pytest.raises(TypeError, match="float"):
        canonical_bytes({"latency_p95_ms": 1.5})


def test_cenario_fixo_basico_roda_a_rodada_inteira_de_forma_reproduzivel() -> None:
    cenario = load_scenario(RAIZ / "scenarios" / "fixo-basico.yaml")
    a, b = Engine.from_seed(cenario), Engine.from_seed(cenario)
    relatorio = a.advance(cenario.duration_ticks)
    b.advance(cenario.duration_ticks)
    assert relatorio.stop_reason is StopReason.ROUND_END
    assert a.state.to_bytes() == b.state.to_bytes()
    # confere com a conta do próprio cenário: 1.920 centavos/h x 8 h
    assert a.state.cost_cent == 15_360
    # dia comum: a fila não estoura a meta de latência em nenhum serviço
    assert not any(e.code is EventCode.LATENCY_HIGH for e in relatorio.events)
