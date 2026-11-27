import { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth';
import { AlertaErro } from '../components/ui';

export default function Login() {
  const { entrar } = useAuth();
  const nav = useNavigate();
  const loc = useLocation();
  const [login, setLogin] = useState('');
  const [senha, setSenha] = useState('');
  const [ver, setVer] = useState(false);
  const [erro, setErro] = useState(null);
  const [enviando, setEnviando] = useState(false);

  async function enviar(e) {
    e.preventDefault();
    setEnviando(true);
    setErro(null);
    try {
      const u = await entrar(login.trim(), senha);
      nav(loc.state?.de ?? (u.perfil === 'GESTOR' ? '/gestor' : '/atendente'), { replace: true });
    } catch (err) {
      setErro(err);
    } finally {
      setEnviando(false);
    }
  }

  return (
    <section className="pagina estreita" aria-labelledby="l-titulo">
      <h1 id="l-titulo">Entrar</h1>
      <p>Acesso restrito a atendentes e ao gestor.</p>
      <form onSubmit={enviar} className="form">
        <AlertaErro erro={erro} />
        <label>Usuário
          <input value={login} onChange={(e) => setLogin(e.target.value)} autoComplete="username" required autoFocus />
        </label>
        <label>Senha
          <input type={ver ? 'text' : 'password'} value={senha} onChange={(e) => setSenha(e.target.value)} autoComplete="current-password" required />
        </label>
        <label className="check"><input type="checkbox" checked={ver} onChange={(e) => setVer(e.target.checked)} /> Mostrar senha</label>
        <button className="btn btn-primario" disabled={enviando}>{enviando ? 'Entrando…' : 'Entrar'}</button>
      </form>
    </section>
  );
}
