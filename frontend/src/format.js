export const ROTULO_TIPO = { SP: 'Prioritária', SG: 'Geral', SE: 'Retirada de exames' };
export const ROTULO_STATUS = {
  EMITIDA: 'Emitida', AGUARDANDO: 'Aguardando', CHAMADA: 'Chamada', CHAMADA_NOVAMENTE: 'Chamada novamente',
  EM_ATENDIMENTO: 'Em atendimento', ATENDIDA: 'Atendida', NAO_COMPARECEU: 'Não compareceu',
};
export const ESTADOS_FINAIS = ['ATENDIDA', 'NAO_COMPARECEU'];

/** O back end usa horário local de Recife (UTC-3, sem horário de verão) sem fuso no texto. */
export function paraData(iso) {
  return iso ? new Date(`${iso}-03:00`) : null;
}
export const hora = (iso) => (iso ? iso.slice(11, 19) : '—');
export const dataHora = (iso) => (iso ? `${iso.slice(8, 10)}/${iso.slice(5, 7)}/${iso.slice(0, 4)} ${iso.slice(11, 19)}` : '');

export function duracao(seg) {
  if (seg == null) return '—';
  const s = Math.max(0, Math.round(seg));
  const m = Math.floor(s / 60);
  return m ? `${m} min ${String(s % 60).padStart(2, '0')} s` : `${s} s`;
}
export const cronometro = (ms) => {
  const s = Math.max(0, Math.floor(ms / 1000));
  return `${String(Math.floor(s / 60)).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
};
export const hojeRecife = () => new Date(Date.now() - 3 * 3600e3).toISOString().slice(0, 10);
export const ontemRecife = () => new Date(Date.now() - 27 * 3600e3).toISOString().slice(0, 10);
export const pct = (v) => (v == null ? '—' : `${String(v).replace('.', ',')}%`);
/** "261123-SP001" -> "SP 001" */
export const senhaCurta = (numero) => { const m = /-(\w{2})(\d+)$/.exec(numero || ''); return m ? `${m[1]} ${m[2]}` : numero; };
