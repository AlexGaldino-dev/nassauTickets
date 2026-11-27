import { useState } from 'react';
import Relatorios from './gestor/Relatorios';
import Cadastros from './gestor/Cadastros';
import Simulacao from './gestor/Simulacao';

const ABAS = [['rel', 'Relatórios e desempenho', Relatorios], ['cad', 'Cadastros', Cadastros], ['sim', 'Simulação', Simulacao]];

export default function Gestor() {
  const [aba, setAba] = useState('rel');
  const Atual = ABAS.find(([k]) => k === aba)[2];
  return (
    <section className="pagina larga" aria-labelledby="g-titulo">
      <h1 id="g-titulo">Gestão</h1>
      <div role="tablist" aria-label="Seções da gestão" className="abas">
        {ABAS.map(([k, rot]) => (
          <button key={k} role="tab" id={`aba-${k}`} aria-selected={aba === k} aria-controls="painel-aba" tabIndex={aba === k ? 0 : -1}
                  onClick={() => setAba(k)}
                  onKeyDown={(e) => {
                    const i = ABAS.findIndex(([x]) => x === aba);
                    if (e.key === 'ArrowRight') setAba(ABAS[(i + 1) % ABAS.length][0]);
                    if (e.key === 'ArrowLeft') setAba(ABAS[(i + ABAS.length - 1) % ABAS.length][0]);
                  }}>{rot}</button>
        ))}
      </div>
      <div role="tabpanel" id="painel-aba" aria-labelledby={`aba-${aba}`}><Atual /></div>
    </section>
  );
}
