// Cliente da API. Normaliza erros e distingue "servidor indisponível" de erros de regra de negócio.
const ORIGEM = import.meta.env.VITE_API_ORIGIN || '';
const BASE = `${ORIGEM}/api/v1`;

export class ApiError extends Error {
  constructor(status, codigo, mensagem, detalhes = null) {
    super(mensagem);
    this.status = status;
    this.codigo = codigo;
    this.detalhes = detalhes;
  }
  /** Sem conexão, 502/503/504 (back end ou banco fora do ar). */
  get indisponivel() {
    return this.status === 0 || [502, 503, 504].includes(this.status);
  }
}

let token = null;
let aoNaoAutorizado = () => {};
export const setToken = (t) => { token = t; };
export const setAoNaoAutorizado = (fn) => { aoNaoAutorizado = fn; };

async function req(metodo, caminho, { corpo, params, auth = true, timeout = 8000 } = {}) {
  const url = new URL(BASE + caminho, window.location.origin);
  Object.entries(params || {}).forEach(([k, v]) => v !== '' && v != null && url.searchParams.set(k, v));
  const headers = { Accept: 'application/json' };
  if (corpo !== undefined) headers['Content-Type'] = 'application/json';
  if (auth && token) headers.Authorization = `Bearer ${token}`;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeout);
  let res;
  try {
    res = await fetch(url, { method: metodo, headers, signal: ctrl.signal, body: corpo !== undefined ? JSON.stringify(corpo) : undefined });
  } catch {
    throw new ApiError(0, 'SEM_CONEXAO', 'Sem conexão com o servidor.');
  } finally {
    clearTimeout(timer);
  }
  let dados = null;
  try { dados = JSON.parse(await res.text()); } catch { /* corpo vazio ou não JSON */ }
  if (!res.ok) {
    const e = dados?.erro;
    if (res.status === 401 && auth && token) aoNaoAutorizado();
    throw new ApiError(res.status, e?.codigo ?? 'ERRO', e?.mensagem ?? `Erro ${res.status}`, e?.detalhes ?? null);
  }
  return dados;
}

/** Texto amigável (acessível) para exibir ao usuário. */
export function mensagemErro(e) {
  if (!(e instanceof ApiError)) return 'Ocorreu um erro inesperado.';
  if (e.indisponivel) return 'Sistema temporariamente indisponível. Tente novamente em instantes.';
  return e.message;
}

export async function saude() {
  try {
    const r = await fetch(`${ORIGEM}/saude/pronto`, { cache: 'no-store' });
    return r.ok ? 'ok' : 'banco';
  } catch {
    return 'offline';
  }
}

const post = (c, corpo = {}) => req('POST', c, { corpo });
export const api = {
  login: (login, senha) => req('POST', '/auth/login', { corpo: { login, senha }, auth: false }),
  me: () => req('GET', '/auth/me'),
  emitirSenha: (tipo) => req('POST', '/senhas', { corpo: { tipo }, auth: false }),
  painel: () => req('GET', '/painel', { auth: false }),
  filaResumo: () => req('GET', '/fila/resumo'),
  guiches: () => req('GET', '/guiches'),
  atual: () => req('GET', '/atendimentos/atual'),
  chamarProximo: (guiche) => post('/atendimentos/chamar-proximo', { guiche }),
  chamarNovamente: (id) => post(`/atendimentos/${id}/chamar-novamente`),
  iniciar: (id) => post(`/atendimentos/${id}/iniciar`),
  encerrar: (id, simular) => post(`/atendimentos/${id}/encerrar`, { simular_duracao: !!simular }),
  naoComparecimento: (id) => post(`/atendimentos/${id}/nao-comparecimento`),
  usuarios: () => req('GET', '/gestao/usuarios'),
  criarUsuario: (d) => post('/gestao/usuarios', d),
  atualizarUsuario: (id, d) => req('PATCH', `/gestao/usuarios/${id}`, { corpo: d }),
  guichesGestao: () => req('GET', '/gestao/guiches'),
  criarGuiche: (numero) => post('/gestao/guiches', { numero }),
  atualizarGuiche: (n, ativo) => req('PATCH', `/gestao/guiches/${n}`, { corpo: { ativo } }),
  simular: (d) => req('POST', '/gestao/simulacao', { corpo: d, timeout: 60000 }),
  relatorio: (nome, params) => req('GET', `/relatorios/${nome}`, { params }),
};
