import { useEffect, useRef, useState } from 'react';
import { api } from '../api';
import { usePolling } from '../hooks';
import { audioSuportado, falar, textoChamada } from '../speech';
import { hora, senhaCurta } from '../format';
import { Alerta } from '../components/ui';

const CACHE = 'lab.painel';
const lerCache = () => { try { return JSON.parse(localStorage.getItem(CACHE)); } catch { return null; } };

export default function Painel() {
  const { data, erro, em } = usePolling(api.painel, 2000);
  const [cache] = useState(lerCache);
  const [audio, setAudio] = useState(false);
  const [anuncio, setAnuncio] = useState('');
  const vistos = useRef(new Set((cache?.ultimas_chamadas ?? []).map((i) => i.chamada_id)));
  const primeira = useRef(!cache);

  // Mantém a última leitura válida (modo degradado: servidor/banco fora do ar).
  const atual = data ?? cache;
  const itens = atual?.ultimas_chamadas ?? [];
  const degradado = Boolean(erro);

  useEffect(() => {
    if (!data) return;
    localStorage.setItem(CACHE, JSON.stringify(data));
    const novos = data.ultimas_chamadas.filter((i) => !vistos.current.has(i.chamada_id)).reverse(); // mais antigas primeiro
    data.ultimas_chamadas.forEach((i) => vistos.current.add(i.chamada_id));
    if (primeira.current) { primeira.current = false; return; } // não repete chamadas antigas ao abrir o painel
    novos.forEach((i) => {
      const texto = textoChamada({ tipo: i.tipo, sequencia: i.sequencia, guiche: i.guiche, chamada: i.chamada });
      setAnuncio(texto); // região aria-live para leitores de tela
      if (audio) falar(texto);
    });
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps

  const atualItem = itens[0];
  const anteriores = itens.slice(1);

  return (
    <section className="painel" aria-labelledby="p-titulo">
      <h1 id="p-titulo" className="sr-only">Painel de chamadas</h1>
      <div className="painel-barra">
        {audioSuportado()
          ? <button type="button" className="btn" aria-pressed={audio} onClick={() => { setAudio((a) => !a); if (!audio) falar('Áudio do painel ativado.'); }}>
              {audio ? '🔊 Áudio ativado' : '🔇 Ativar áudio'}
            </button>
          : <span>Áudio indisponível neste navegador.</span>}
      </div>
      {degradado && (
        <Alerta tipo="aviso">
          {atual ? `Instabilidade no sistema. Exibindo as últimas informações recebidas${em ? ` (${em.toLocaleTimeString('pt-BR')})` : ''}.`
                 : 'Sistema temporariamente indisponível. Aguarde ou procure a recepção.'}
        </Alerta>
      )}
      {atual?.expediente_aberto === false && <Alerta tipo="aviso">Atendimento encerrado. Expediente das 07h às 17h.</Alerta>}

      {atualItem ? (
        <div className={`painel-atual tipo-${atualItem.tipo}`} key={atualItem.chamada_id}>
          {atualItem.ultima_chamada && <p className="selo-ultima">ÚLTIMA CHAMADA</p>}
          <p className="painel-rotulo">Senha</p>
          <p className="painel-senha">{senhaCurta(atualItem.senha)}</p>
          <p className="painel-rotulo">Guichê</p>
          <p className="painel-guiche">{atualItem.guiche}</p>
        </div>
      ) : (
        !degradado && <p className="lead painel-vazio">Aguardando a primeira chamada.</p>
      )}

      <h2 className="painel-sub">Últimas senhas chamadas</h2>
      <ol className="painel-lista">
        {anteriores.map((i) => (
          <li key={i.chamada_id} className={`tipo-${i.tipo}`}>
            <span className="pl-senha">{senhaCurta(i.senha)}</span>
            <span>Guichê {i.guiche}</span>
            {i.ultima_chamada && <span className="selo-mini">última chamada</span>}
            <span className="pl-hora">{hora(i.chamada_em)}</span>
          </li>
        ))}
        {anteriores.length === 0 && <li className="vazio">—</li>}
      </ol>
      <div className="sr-only" aria-live="polite" role="status">{anuncio}</div>
    </section>
  );
}
