import { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { saude } from '../api';
import { useAuth } from '../auth';

const CHAVE_FONTE = 'lab.fonte';
const CHAVE_CONTRASTE = 'lab.contraste';

/** Acessibilidade: tamanho da fonte e alto contraste (persistidos). */
function ControlesAcessibilidade() {
  const [fonte, setFonte] = useState(() => Number(localStorage.getItem(CHAVE_FONTE)) || 100);
  const [alto, setAlto] = useState(() => localStorage.getItem(CHAVE_CONTRASTE) === '1');
  useEffect(() => {
    document.documentElement.style.fontSize = `${fonte}%`;
    localStorage.setItem(CHAVE_FONTE, String(fonte));
  }, [fonte]);
  useEffect(() => {
    document.documentElement.dataset.contraste = alto ? 'alto' : 'normal';
    localStorage.setItem(CHAVE_CONTRASTE, alto ? '1' : '0');
  }, [alto]);
  return (
    <div className="a11y" role="group" aria-label="Opções de acessibilidade">
      <button type="button" onClick={() => setFonte((f) => Math.max(80, f - 10))} aria-label="Diminuir tamanho do texto">A−</button>
      <button type="button" onClick={() => setFonte(100)} aria-label="Tamanho padrão do texto">A</button>
      <button type="button" onClick={() => setFonte((f) => Math.min(160, f + 10))} aria-label="Aumentar tamanho do texto">A+</button>
      <button type="button" onClick={() => setAlto((v) => !v)} aria-pressed={alto}>Alto contraste</button>
    </div>
  );
}

/** Avisa quando o back end ou o banco estão fora do ar (recuperação de desastres). */
function BannerConexao() {
  const [estado, setEstado] = useState('ok');
  useEffect(() => {
    let parar = false;
    let timer;
    let falhas = 0;
    const ciclo = async () => {
      const r = await saude();
      if (parar) return;
      falhas = r === 'ok' ? 0 : falhas + 1;
      setEstado(r);
      timer = setTimeout(ciclo, Math.min(10000 * 2 ** Math.min(falhas, 2), 40000));
    };
    ciclo();
    return () => { parar = true; clearTimeout(timer); };
  }, []);
  if (estado === 'ok') return <div role="status" className="sr-only" />;
  return (
    <div className="banner-conexao" role="alert">
      {estado === 'offline'
        ? 'Sem conexão com o servidor. Tentando reconectar automaticamente…'
        : 'Banco de dados indisponível. O sistema está em modo degradado e tentando reconectar…'}
    </div>
  );
}

export default function Layout({ compacto = false }) {
  const { usuario, sair } = useAuth();
  const nav = useNavigate();
  return (
    <>
      <a className="skip" href="#conteudo">Ir para o conteúdo principal</a>
      <header className="topo">
        <Link to="/" className="marca" aria-label="Laboratório de Análises Clínicas — página inicial">
          <span aria-hidden="true">✚</span> Laboratório · Atendimento
        </Link>
        {!compacto && (
          <nav aria-label="Principal">
            <NavLink to="/totem">Tótem</NavLink>
            <NavLink to="/painel">Painel</NavLink>
            {usuario?.perfil === 'ATENDENTE' && <NavLink to="/atendente">Atendimento</NavLink>}
            {usuario?.perfil === 'GESTOR' && <NavLink to="/gestor">Gestão</NavLink>}
            {usuario
              ? <button type="button" className="link" onClick={() => { sair(); nav('/'); }}>Sair ({usuario.nome})</button>
              : <NavLink to="/login">Entrar</NavLink>}
          </nav>
        )}
        <ControlesAcessibilidade />
      </header>
      <BannerConexao />
      <main id="conteudo" tabIndex={-1}><Outlet /></main>
    </>
  );
}
