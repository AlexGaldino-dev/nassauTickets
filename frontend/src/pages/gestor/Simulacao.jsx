import { useState } from 'react';
import { api } from '../../api';
import { ontemRecife } from '../../format';
import { Alerta, AlertaErro } from '../../components/ui';

export default function Simulacao() {
  const [f, setF] = useState({ data: ontemRecife(), total_senhas: 80, guiches: 3, seed: '' });
  const [enviando, setEnviando] = useState(false);
  const [erro, setErro] = useState(null);
  const [res, setRes] = useState(null);

  async function enviar(e) {
    e.preventDefault();
    setEnviando(true); setErro(null); setRes(null);
    try {
      const corpo = { data: f.data, total_senhas: Number(f.total_senhas), guiches: Number(f.guiches) };
      if (f.seed !== '') corpo.seed = Number(f.seed);
      setRes(await api.simular(corpo));
    } catch (err) { setErro(err); } finally { setEnviando(false); }
  }
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  return (
    <div>
      <h2>Simular um dia de expediente</h2>
      <p>Gera senhas e atendimentos usando as regras reais do sistema (alternância, TM simulado, não comparecimento e descarte) para popular relatórios e indicadores. Só é permitido para datas anteriores a hoje e sem senhas.</p>
      <form className="form linha" onSubmit={enviar}>
        <label>Data<input type="date" required max={ontemRecife()} value={f.data} onChange={set('data')} /></label>
        <label>Total de senhas<input type="number" min={1} max={500} required value={f.total_senhas} onChange={set('total_senhas')} /></label>
        <label>Guichês<input type="number" min={1} max={10} required value={f.guiches} onChange={set('guiches')} /></label>
        <label>Semente (opcional)<input type="number" value={f.seed} onChange={set('seed')} /></label>
        <button className="btn btn-primario" disabled={enviando}>{enviando ? 'Simulando…' : 'Simular'}</button>
      </form>
      <AlertaErro erro={erro} />
      {res && <Alerta tipo="info">Dia {res.data} simulado: {res.emitidas} senhas emitidas, {res.descartadas_fim_expediente} descartadas no fim do expediente, {res.guiches_usados} guichê(s) em uso. Veja em “Relatórios”.</Alerta>}
    </div>
  );
}
