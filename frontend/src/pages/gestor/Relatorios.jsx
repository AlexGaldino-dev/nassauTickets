import { useCallback, useEffect, useState } from 'react';
import { api } from '../../api';
import { baixarCsv, paraCsv } from '../../csv';
import { dataHora, duracao, hojeRecife, hora, pct, ROTULO_STATUS } from '../../format';
import { AlertaErro, Barras, Stat, Tabela } from '../../components/ui';

const POR_PAGINA = 25;
const COL_DET = [
  { titulo: 'Senha', valor: (l) => l.numero }, { titulo: 'Tipo', valor: (l) => l.tipo },
  { titulo: 'Emissão', valor: (l) => dataHora(l.emitida_em) },
  { titulo: 'Início do atendimento', valor: (l) => dataHora(l.inicio_atendimento_em) },
  { titulo: 'Fim do atendimento', valor: (l) => dataHora(l.fim_atendimento_em) },
  { titulo: 'Guichê', valor: (l) => l.guiche ?? '' }, { titulo: 'Situação', valor: (l) => ROTULO_STATUS[l.status] },
];
const COL_AUD = [
  { titulo: 'Atendente', valor: (l) => l.atendente }, { titulo: 'Guichê', valor: (l) => l.guiche },
  { titulo: 'Senha', valor: (l) => l.senha }, { titulo: '1ª chamada', valor: (l) => hora(l.primeira_chamada_em) },
  { titulo: '2ª chamada', valor: (l) => (l.segunda_chamada_em ? hora(l.segunda_chamada_em) : '') },
  { titulo: 'Início', valor: (l) => (l.inicio_atendimento_em ? hora(l.inicio_atendimento_em) : '') },
  { titulo: 'Fim', valor: (l) => (l.fim_atendimento_em ? hora(l.fim_atendimento_em) : '') },
];
const csvDados = (cols) => cols.map((c) => ({ ...c, valor: (l) => c.valor(l) }));

function Paginacao({ pag, total, onMudar }) {
  const paginas = Math.max(1, Math.ceil(total / POR_PAGINA));
  return (
    <nav className="paginacao" aria-label="Paginação">
      <button type="button" className="btn" disabled={pag <= 1} onClick={() => onMudar(pag - 1)}>Anterior</button>
      <span>Página {pag} de {paginas} ({total} registros)</span>
      <button type="button" className="btn" disabled={pag >= paginas} onClick={() => onMudar(pag + 1)}>Próxima</button>
    </nav>
  );
}

export default function Relatorios() {
  const [periodo, setPeriodo] = useState('diario');
  const [data, setData] = useState(hojeRecife());
  const [mes, setMes] = useState(hojeRecife().slice(0, 7));
  const [pd, setPd] = useState(1);
  const [pa, setPa] = useState(1);
  const [d, setD] = useState(null);
  const [erro, setErro] = useState(null);
  const [carregando, setCarregando] = useState(false);

  const params = periodo === 'diario' ? { periodo, data } : { periodo, mes };
  const carregar = useCallback(async () => {
    setCarregando(true);
    setErro(null);
    const p = { periodo, ...(periodo === 'diario' ? { data } : { mes }) };
    try {
      const [geral, tipo, tm, ind, det, aud] = await Promise.all([
        api.relatorio('quantitativo-geral', p), api.relatorio('quantitativo-por-tipo', p), api.relatorio('tm', p),
        api.relatorio('desempenho', p), api.relatorio('detalhado', { ...p, pagina: pd, por_pagina: POR_PAGINA }),
        api.relatorio('auditoria', { ...p, pagina: pa, por_pagina: POR_PAGINA }),
      ]);
      setD({ geral: geral.quantitativo, tipo: tipo.por_tipo, tm, ind: ind.indicadores, det, aud });
    } catch (e) { setErro(e); } finally { setCarregando(false); }
  }, [periodo, data, mes, pd, pa]);
  useEffect(() => { carregar(); }, [carregar]);

  const q = d?.geral;
  const mudarFiltro = (fn) => (e) => { fn(e.target.value); setPd(1); setPa(1); };

  return (
    <div className="relatorios">
      <form className="linha" onSubmit={(e) => { e.preventDefault(); carregar(); }}>
        <label>Período
          <select value={periodo} onChange={mudarFiltro(setPeriodo)}><option value="diario">Diário</option><option value="mensal">Mensal</option></select>
        </label>
        {periodo === 'diario'
          ? <label>Data<input type="date" value={data} onChange={mudarFiltro(setData)} required /></label>
          : <label>Mês<input type="month" value={mes} onChange={mudarFiltro(setMes)} required /></label>}
        <button className="btn" disabled={carregando}>{carregando ? 'Atualizando…' : 'Atualizar'}</button>
      </form>
      <AlertaErro erro={erro} />
      {d && (<>
        <h2>Quantitativo geral</h2>
        <div className="stats">
          <Stat rotulo="Senhas emitidas" valor={q.emitidas} /><Stat rotulo="Senhas atendidas" valor={q.atendidas} />
          <Stat rotulo="Não compareceram" valor={q.nao_compareceu} /><Stat rotulo="Descartadas" valor={q.descartadas} />
        </div>

        <h2>Quantitativo por prioridade</h2>
        <Tabela legenda="Senhas emitidas e atendidas por tipo" linhas={['SP', 'SE', 'SG'].map((t) => ({ id: t, t, ...d.tipo[t] }))}
          colunas={[{ titulo: 'Tipo', valor: (l) => l.t }, { titulo: 'Emitidas', valor: (l) => l.emitidas }, { titulo: 'Atendidas', valor: (l) => l.atendidas },
                    { titulo: 'Não compareceram', valor: (l) => l.nao_compareceu }, { titulo: 'Descartadas', valor: (l) => l.descartadas }]} />

        <h2>Tempo médio de atendimento (TM)</h2>
        <Tabela legenda="TM por tipo de senha" linhas={['SP', 'SE', 'SG'].map((t) => ({ id: t, t, ...d.tm.por_tipo[t] }))}
          colunas={[{ titulo: 'Tipo', valor: (l) => l.t }, { titulo: 'Atendimentos', valor: (l) => l.atendimentos },
                    { titulo: 'TM', valor: (l) => duracao(l.tm_atendimento_seg) }, { titulo: 'Mínimo', valor: (l) => duracao(l.minimo_seg) },
                    { titulo: 'Máximo', valor: (l) => duracao(l.maximo_seg) }, { titulo: 'Espera média', valor: (l) => duracao(l.tm_espera_seg) },
                    { titulo: 'Referência', valor: (l) => l.referencia_simulada }]} />

        <h2>Indicadores de desempenho</h2>
        <div className="stats">
          <Stat rotulo="Espera média" valor={duracao(d.ind.tempo_medio_espera_seg)} detalhe={`Maior: ${duracao(d.ind.maior_espera_seg)}`} />
          <Stat rotulo="Atendimento médio" valor={duracao(d.ind.tempo_medio_atendimento_seg)} />
          <Stat rotulo="Taxa de atendimento" valor={pct(d.ind.taxa_atendimento_pct)} />
          <Stat rotulo="Não comparecimento" valor={pct(d.ind.taxa_nao_comparecimento_pct)} />
          <Stat rotulo="Descarte" valor={pct(d.ind.taxa_descarte_pct)} />
        </div>
        <div className="graficos">
          <Barras titulo="Atendimentos por guichê" dados={d.ind.atendimentos_por_guiche} />
          <Barras titulo="Atendimentos por atendente" dados={d.ind.atendimentos_por_atendente} />
          <Barras titulo="Atendimentos por hora" dados={d.ind.atendimentos_por_hora} />
        </div>

        <h2>Relatório detalhado por senha</h2>
        <button type="button" className="btn" onClick={() => baixarCsv(`detalhado-${periodo === 'diario' ? data : mes}.csv`, paraCsv(d.det.itens, csvDados(COL_DET)))}>Exportar página (CSV)</button>
        <Tabela legenda="Relatório detalhado" colunas={COL_DET} linhas={d.det.itens} />
        <Paginacao pag={pd} total={d.det.total} onMudar={setPd} />

        <h2>Auditoria</h2>
        <button type="button" className="btn" onClick={() => baixarCsv(`auditoria-${periodo === 'diario' ? data : mes}.csv`, paraCsv(d.aud.itens, csvDados(COL_AUD)))}>Exportar página (CSV)</button>
        <Tabela legenda="Relatório de auditoria" colunas={COL_AUD} linhas={d.aud.itens} />
        <Paginacao pag={pa} total={d.aud.total} onMudar={setPa} />
      </>)}
    </div>
  );
}
