/** CSV para Excel pt-BR (separador ';', BOM UTF-8). Neutraliza injeção de fórmulas (=,+,-,@). */
const celula = (v) => {
  let t = v == null ? '' : String(v);
  if (/^[=+\-@]/.test(t)) t = `'${t}`;
  return /[";\n]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t;
};

export function paraCsv(linhas, colunas) {
  const cab = colunas.map((c) => celula(c.titulo)).join(';');
  return [cab, ...linhas.map((l) => colunas.map((c) => celula(c.valor(l))).join(';'))].join('\r\n');
}

export function baixarCsv(nome, texto) {
  const url = URL.createObjectURL(new Blob(['\ufeff', texto], { type: 'text/csv;charset=utf-8' }));
  const a = Object.assign(document.createElement('a'), { href: url, download: nome });
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}
