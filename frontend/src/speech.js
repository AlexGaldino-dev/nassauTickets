// Áudio das chamadas (Web Speech API, 100% no navegador, sem dependências).
const NUM = ['zero', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove'];
export const NOME_TIPO = { SP: 'prioritária', SG: 'geral', SE: 'retirada de exames' };

export function digitosPorExtenso(seq) {
  return String(seq).padStart(3, '0').split('').map((d) => NUM[Number(d)]).join(' ');
}

/** Informa prioridade, sequencial e guichê. Na 2ª chamada é precedido por "Última chamada". */
export function textoChamada({ tipo, sequencia, guiche, chamada }) {
  const prefixo = chamada === 2 ? 'Última chamada. ' : '';
  return `${prefixo}Senha ${NOME_TIPO[tipo] ?? tipo}, ${tipo.split('').join(' ')} ${digitosPorExtenso(sequencia)}. Guichê ${guiche}.`;
}

export const audioSuportado = () => typeof window !== 'undefined' && 'speechSynthesis' in window;

export function falar(texto) {
  if (!audioSuportado()) return;
  const u = new SpeechSynthesisUtterance(texto);
  u.lang = 'pt-BR';
  u.rate = 0.9;
  const voz = window.speechSynthesis.getVoices().find((v) => v.lang?.toLowerCase().startsWith('pt-br'));
  if (voz) u.voice = voz;
  window.speechSynthesis.speak(u); // enfileira: chamadas simultâneas são faladas em ordem
}
