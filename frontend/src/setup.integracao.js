// jsdom usa o próprio AbortController, que o fetch nativo do Node rejeita.
// Em navegador real isso não ocorre; aqui só removemos o `signal` no ambiente de teste.
const fetchNode = globalThis.fetch;
globalThis.fetch = (url, opcoes = {}) => {
  const { signal, ...resto } = opcoes; // eslint-disable-line no-unused-vars
  return fetchNode(String(url), resto);
};
