import { mensagemErro } from '../api';

/** Mensagem de erro/aviso anunciada por leitores de tela. */
export function Alerta({ children, tipo = 'erro' }) {
  return <div className={`alerta alerta-${tipo}`} role={tipo === 'erro' ? 'alert' : 'status'}>{children}</div>;
}
export const AlertaErro = ({ erro }) => (erro ? <Alerta>{mensagemErro(erro)}</Alerta> : null);

export const Stat = ({ rotulo, valor, detalhe }) => (
  <div className="stat">
    <div className="stat-valor">{valor ?? '—'}</div>
    <div className="stat-rotulo">{rotulo}</div>
    {detalhe && <div className="stat-detalhe">{detalhe}</div>}
  </div>
);

export const Tabela = ({ legenda, colunas, linhas, vazio = 'Sem dados no período.' }) => (
  <div className="tabela-wrap" tabIndex={0} role="region" aria-label={legenda}>
    <table>
      <caption className="sr-only">{legenda}</caption>
      <thead><tr>{colunas.map((c) => <th key={c.titulo} scope="col">{c.titulo}</th>)}</tr></thead>
      <tbody>
        {linhas.length === 0 && <tr><td colSpan={colunas.length}>{vazio}</td></tr>}
        {linhas.map((l, i) => <tr key={l.id ?? i}>{colunas.map((c) => <td key={c.titulo}>{c.valor(l)}</td>)}</tr>)}
      </tbody>
    </table>
  </div>
);

export const Barras = ({ titulo, dados }) => {
  const itens = Object.entries(dados || {});
  const max = Math.max(1, ...itens.map(([, v]) => v));
  return (
    <figure className="barras">
      <figcaption>{titulo}</figcaption>
      {itens.length === 0 && <p>Sem dados.</p>}
      <ul>
        {itens.map(([k, v]) => (
          <li key={k}>
            <span className="barra-rot">{k}</span>
            <span className="barra-trilho" aria-hidden="true"><span className="barra" style={{ width: `${(v / max) * 100}%` }} /></span>
            <span className="barra-num">{v}</span>
          </li>
        ))}
      </ul>
    </figure>
  );
};
