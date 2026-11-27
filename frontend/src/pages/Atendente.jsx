import { useEffect, useState } from 'react';
import { api } from '../api';
import { useAuth } from '../auth';
import { useAgora, usePolling } from '../hooks';
import { cronometro, ESTADOS_FINAIS, hora, paraData, ROTULO_STATUS, ROTULO_TIPO, senhaCurta } from '../format';
import { Alerta, AlertaErro } from '../components/ui';

const CHAVE_GUICHE = 'lab.guiche';

export default function Atendente() {
  const { usuario } = useAuth();
  const [guiches, setGuiches] = useState([]);
  const [guiche, setGuiche] = useState(sessionStorage.getItem(CHAVE_GUICHE) ?? '');
  const [senha, setSenha] = useState(null);
  const [msg, setMsg] = useState('');
  const [erro, setErro] = useState(null);
  const [ocupado, setOcupado] = useState(false);
  const [demo, setDemo] = useState(false);
  const agora = useAgora();
  const fila = usePolling(api.filaResumo, 5000);

  useEffect(() => {
    api.guiches().then((r) => setGuiches(r.itens)).catch(setErro);
    api.atual().then((r) => setSenha(r.senha)).catch(setErro);
  }, []);

  useEffect(() => { if (guiche) sessionStorage.setItem(CHAVE_GUICHE, guiche); }, [guiche]);

  async function executar(fn, concluido) {
    setOcupado(true);
    setErro(null);
    setMsg('');
    try { concluido(await fn()); } catch (e) { setErro(e); } finally { setOcupado(false); }
  }

  const chamarProximo = () => executar(() => api.chamarProximo(Number(guiche)), (r) => {
    setSenha(r.senha);
    setMsg(r.senha ? `Senha ${senhaCurta(r.senha.numero)} chamada no guichê ${guiche}.` : 'Não há senhas aguardando.');
  });
  const acao = (fn, texto) => () => executar(() => fn(senha.id), (r) => {
    const final = ESTADOS_FINAIS.includes(r.senha.status);
    setSenha(final ? null : r.senha);
    setMsg(`Senha ${senhaCurta(r.senha.numero)}: ${texto}`);
  });

  const st = senha?.status;
  const podeProximo = Boolean(guiche) && (!senha || st === 'CHAMADA_NOVAMENTE');
  const inicio = paraData(senha?.inicio_atendimento_em);
  const resumo = fila.data;

  return (
    <section className="pagina" aria-labelledby="a-titulo">
      <h1 id="a-titulo">Terminal do atendente</h1>
      <p>Olá, {usuario.nome}.</p>

      <div className="linha">
        <label>Meu guichê
          <select value={guiche} onChange={(e) => setGuiche(e.target.value)} disabled={Boolean(senha)}>
            <option value="">Selecione…</option>
            {guiches.map((g) => <option key={g.numero} value={g.numero}>Guichê {g.numero}</option>)}
          </select>
        </label>
        <label className="check"><input type="checkbox" checked={demo} onChange={(e) => setDemo(e.target.checked)} /> Modo demonstração (simular duração do atendimento)</label>
      </div>

      <div className="fila-resumo" aria-label="Senhas aguardando">
        {['SP', 'SE', 'SG'].map((t) => (
          <span key={t} className={`chip tipo-${t}`}>{t}: <strong>{resumo?.aguardando?.[t] ?? '—'}</strong> aguardando</span>
        ))}
        {resumo && !resumo.expediente_aberto && <span className="chip">Fora do expediente</span>}
      </div>

      <AlertaErro erro={erro} />
      {msg && <Alerta tipo="info">{msg}</Alerta>}

      {senha ? (
        <div className={`atual tipo-${senha.tipo}`} aria-live="polite">
          <p className="atual-tipo">{ROTULO_TIPO[senha.tipo]} · {ROTULO_STATUS[st]}</p>
          <p className="atual-senha">{senhaCurta(senha.numero)}</p>
          <dl className="atual-dados">
            <div><dt>Guichê</dt><dd>{senha.guiche}</dd></div>
            <div><dt>1ª chamada</dt><dd>{hora(senha.primeira_chamada_em)}</dd></div>
            <div><dt>2ª chamada</dt><dd>{hora(senha.segunda_chamada_em)}</dd></div>
            <div><dt>Início</dt><dd>{hora(senha.inicio_atendimento_em)}</dd></div>
          </dl>
          {st === 'EM_ATENDIMENTO' && inicio && <p className="cronometro" aria-label="Tempo de atendimento">{cronometro(agora - inicio.getTime())}</p>}
        </div>
      ) : (
        <p className="lead">Nenhuma senha em atendimento.</p>
      )}

      <div className="acoes">
        <button type="button" className="btn btn-primario" disabled={ocupado || !podeProximo} onClick={chamarProximo}>Chamar próximo</button>
        <button type="button" className="btn" disabled={ocupado || st !== 'CHAMADA'} onClick={acao(api.chamarNovamente, 'chamada novamente (última chamada).')}>Chamar novamente</button>
        <button type="button" className="btn" disabled={ocupado || !['CHAMADA', 'CHAMADA_NOVAMENTE'].includes(st)} onClick={acao(api.iniciar, 'atendimento iniciado.')}>Iniciar atendimento</button>
        <button type="button" className="btn btn-sucesso" disabled={ocupado || st !== 'EM_ATENDIMENTO'}
                onClick={() => executar(() => api.encerrar(senha.id, demo), (r) => { setSenha(null); setMsg(`Senha ${senhaCurta(r.senha.numero)}: atendimento encerrado.`); })}>Encerrar atendimento</button>
        <button type="button" className="btn btn-perigo" disabled={ocupado || st !== 'CHAMADA_NOVAMENTE'} onClick={acao(api.naoComparecimento, 'cliente não compareceu.')}>Não compareceu</button>
      </div>
      {st === 'CHAMADA_NOVAMENTE' && <p className="dica">Após a 2ª chamada, ao chamar o próximo a senha atual é encerrada como “não compareceu”.</p>}
      {!guiche && <p className="dica">Selecione seu guichê para chamar senhas.</p>}
    </section>
  );
}
