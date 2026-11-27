import { Link } from 'react-router-dom';

const ITENS = [
  ['/totem', 'Tótem', 'Cliente: emitir senha (prioritária, geral ou retirada de exames).'],
  ['/painel', 'Painel de chamadas', 'Exibe as 5 últimas senhas chamadas, com áudio.'],
  ['/atendente', 'Terminal do atendente', 'Chamar, iniciar e encerrar atendimentos (login).'],
  ['/gestor', 'Gestão', 'Cadastros, relatórios, auditoria e desempenho (login de gestor).'],
];

export default function Home() {
  return (
    <section className="pagina">
      <h1>Sistema de Controle de Atendimento</h1>
      <p className="lead">Laboratório de Análises Clínicas · expediente das 07h às 17h.</p>
      <ul className="cards">
        {ITENS.map(([to, t, d]) => (
          <li key={to}><Link to={to} className="card"><strong>{t}</strong><span>{d}</span></Link></li>
        ))}
      </ul>
    </section>
  );
}
