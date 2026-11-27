import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { api, setAoNaoAutorizado, setToken } from './api';
import { Alerta } from './components/ui';

const CHAVE = 'lab.sessao';
const AuthCtx = createContext(null);
export const useAuth = () => useContext(AuthCtx);

function lerSessao() {
  try { return JSON.parse(sessionStorage.getItem(CHAVE)); } catch { return null; }
}

export function AuthProvider({ children }) {
  const inicial = lerSessao();
  if (inicial) setToken(inicial.token);
  const [usuario, setUsuario] = useState(inicial?.usuario ?? null);

  const sair = useCallback(() => {
    setToken(null);
    sessionStorage.removeItem(CHAVE);
    setUsuario(null);
  }, []);

  useEffect(() => {
    setAoNaoAutorizado(sair);
    // Valida a sessão em segundo plano; só desloga em 401 (não em queda do servidor).
    if (inicial) api.me().then(setUsuario).catch(() => {});
  }, [sair]); // eslint-disable-line react-hooks/exhaustive-deps

  const entrar = useCallback(async (login, senha) => {
    const r = await api.login(login, senha);
    setToken(r.access_token);
    sessionStorage.setItem(CHAVE, JSON.stringify({ token: r.access_token, usuario: r.usuario }));
    setUsuario(r.usuario);
    return r.usuario;
  }, []);

  const valor = useMemo(() => ({ usuario, entrar, sair }), [usuario, entrar, sair]);
  return <AuthCtx.Provider value={valor}>{children}</AuthCtx.Provider>;
}

export function Protegida({ perfil, children }) {
  const { usuario } = useAuth();
  const loc = useLocation();
  if (!usuario) return <Navigate to="/login" state={{ de: loc.pathname }} replace />;
  if (perfil && usuario.perfil !== perfil) {
    return <Alerta>Seu perfil ({usuario.perfil.toLowerCase()}) não tem acesso a esta área.</Alerta>;
  }
  return children;
}
