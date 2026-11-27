import { useCallback, useEffect, useState } from 'react';
import { api } from '../../api';
import { Alerta, AlertaErro, Tabela } from '../../components/ui';

export default function Cadastros() {
  const [usuarios, setUsuarios] = useState([]);
  const [guiches, setGuiches] = useState([]);
  const [erro, setErro] = useState(null);
  const [ok, setOk] = useState('');
  const [novo, setNovo] = useState({ nome: '', login: '', senha: '', perfil: 'ATENDENTE' });
  const [numero, setNumero] = useState('');
  const [reset, setReset] = useState({ id: null, senha: '' });

  const carregar = useCallback(async () => {
    try {
      const [u, g] = await Promise.all([api.usuarios(), api.guichesGestao()]);
      setUsuarios(u.itens); setGuiches(g.itens);
    } catch (e) { setErro(e); }
  }, []);
  useEffect(() => { carregar(); }, [carregar]);

  async function tentar(fn, mensagem) {
    setErro(null); setOk('');
    try { await fn(); setOk(mensagem); await carregar(); return true; } catch (e) { setErro(e); return false; }
  }

  return (
    <div className="cadastros">
      <AlertaErro erro={erro} />
      {ok && <Alerta tipo="info">{ok}</Alerta>}

      <h2>Usuários</h2>
      <Tabela legenda="Usuários cadastrados" linhas={usuarios}
        colunas={[{ titulo: 'Nome', valor: (u) => u.nome }, { titulo: 'Login', valor: (u) => u.login }, { titulo: 'Perfil', valor: (u) => u.perfil === 'GESTOR' ? 'Gestor' : 'Atendente' },
                  { titulo: 'Situação', valor: (u) => (u.ativo ? 'Ativo' : 'Inativo') },
                  { titulo: 'Ações', valor: (u) => (
                    <span className="acoes-linha">
                      <button type="button" className="btn" onClick={() => tentar(() => api.atualizarUsuario(u.id, { ativo: !u.ativo }), `Usuário ${u.login} ${u.ativo ? 'desativado' : 'ativado'}.`)}>{u.ativo ? 'Desativar' : 'Ativar'}</button>
                      {reset.id === u.id ? (
                        <form className="inline" onSubmit={async (e) => { e.preventDefault(); if (await tentar(() => api.atualizarUsuario(u.id, { senha: reset.senha }), `Senha de ${u.login} redefinida.`)) setReset({ id: null, senha: '' }); }}>
                          <label className="sr-only" htmlFor={`rs-${u.id}`}>Nova senha de {u.login}</label>
                          <input id={`rs-${u.id}`} type="password" minLength={8} required value={reset.senha} autoComplete="new-password" placeholder="Nova senha" onChange={(e) => setReset({ id: u.id, senha: e.target.value })} />
                          <button className="btn btn-primario">Salvar</button>
                          <button type="button" className="btn" onClick={() => setReset({ id: null, senha: '' })}>Cancelar</button>
                        </form>
                      ) : <button type="button" className="btn" onClick={() => setReset({ id: u.id, senha: '' })}>Redefinir senha</button>}
                    </span>) }]} />

      <h3>Novo usuário</h3>
      <form className="form linha" onSubmit={async (e) => { e.preventDefault(); if (await tentar(() => api.criarUsuario(novo), `Usuário ${novo.login} cadastrado.`)) setNovo({ nome: '', login: '', senha: '', perfil: 'ATENDENTE' }); }}>
        <label>Nome<input value={novo.nome} required minLength={2} onChange={(e) => setNovo({ ...novo, nome: e.target.value })} /></label>
        <label>Login<input value={novo.login} required minLength={3} pattern="[a-z0-9._\-]+" title="Letras minúsculas, números, ponto, hífen ou sublinhado" onChange={(e) => setNovo({ ...novo, login: e.target.value.toLowerCase() })} /></label>
        <label>Senha<input type="password" value={novo.senha} required minLength={8} autoComplete="new-password" onChange={(e) => setNovo({ ...novo, senha: e.target.value })} /></label>
        <label>Perfil<select value={novo.perfil} onChange={(e) => setNovo({ ...novo, perfil: e.target.value })}><option value="ATENDENTE">Atendente</option><option value="GESTOR">Gestor (único)</option></select></label>
        <button className="btn btn-primario">Cadastrar</button>
      </form>
      <p className="dica">A senha deve ter ao menos 8 caracteres, com letras e números.</p>

      <h2>Guichês</h2>
      <Tabela legenda="Guichês cadastrados" linhas={guiches.map((g) => ({ ...g, id: g.numero }))}
        colunas={[{ titulo: 'Guichê', valor: (g) => g.numero }, { titulo: 'Situação', valor: (g) => (g.ativo ? 'Ativo' : 'Inativo') },
                  { titulo: 'Ações', valor: (g) => <button type="button" className="btn" onClick={() => tentar(() => api.atualizarGuiche(g.numero, !g.ativo), `Guichê ${g.numero} ${g.ativo ? 'desativado' : 'ativado'}.`)}>{g.ativo ? 'Desativar' : 'Ativar'}</button> }]} />
      <form className="form linha" onSubmit={async (e) => { e.preventDefault(); if (await tentar(() => api.criarGuiche(Number(numero)), `Guichê ${numero} cadastrado.`)) setNumero(''); }}>
        <label>Novo guichê (número)<input type="number" min={1} max={999} required value={numero} onChange={(e) => setNumero(e.target.value)} /></label>
        <button className="btn btn-primario">Cadastrar guichê</button>
      </form>
    </div>
  );
}
