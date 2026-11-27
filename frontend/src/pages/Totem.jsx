import { useEffect, useState } from 'react';
import { api, mensagemErro } from '../api';
import { usePolling } from '../hooks';
import { senhaCurta } from '../format';
import { Alerta } from '../components/ui';

const OPCOES = [
  { tipo: 'SP', titulo: 'Prioritária', desc: 'Idosos, gestantes, pessoas com deficiência e outros casos previstos em lei' },
  { tipo: 'SG', titulo: 'Atendimento geral', desc: 'Cadastro, coleta e demais atendimentos' },
  { tipo: 'SE', titulo: 'Retirada de exames', desc: 'Retirar resultados de exames já realizados' },
];
const SEGUNDOS_TELA = 15;

export default function Totem() {
  const [carregando, setCarregando] = useState(false);
  const [senha, setSenha] = useState(null);
  const [erro, setErro] = useState(null);
  const [restante, setRestante] = useState(0);
  const painel = usePolling(api.painel, 15000);
  const fechado = painel.data?.expediente_aberto === false;

  // Volta sozinho para a tela inicial (o próximo cliente usa o tótem).
  useEffect(() => {
    if (!senha) return undefined;
    setRestante(SEGUNDOS_TELA);
    const t = setInterval(() => setRestante((r) => r - 1), 1000);
    return () => clearInterval(t);
  }, [senha]);
  useEffect(() => { if (senha && restante <= 0) setSenha(null); }, [restante, senha]);

  async function emitir(tipo) {
    if (carregando) return; // evita senhas duplicadas por duplo toque
    setCarregando(true);
    setErro(null);
    try {
      const r = await api.emitirSenha(tipo);
      setSenha(r.senha);
    } catch (e) {
      setErro(e);
    } finally {
      setCarregando(false);
    }
  }

  if (senha) {
    return (
      <section className="pagina tela-cheia" aria-labelledby="t-senha">
        <h1 id="t-senha">Sua senha</h1>
        <p className="senha-grande" aria-live="assertive">
          <span className="sr-only">Sua senha é </span>{senhaCurta(senha.numero)}
        </p>
        <p className="senha-num">Número completo: {senha.numero}</p>
        <p className="lead">Aguarde ser chamado no painel. Você será informado do guichê.</p>
        <button type="button" className="btn btn-grande" onClick={() => setSenha(null)}>Nova senha ({restante}s)</button>
      </section>
    );
  }

  return (
    <section className="pagina tela-cheia" aria-labelledby="t-titulo">
      <h1 id="t-titulo">Toque para retirar sua senha</h1>
      {fechado && <Alerta tipo="aviso">Atendimento encerrado. O expediente é das 07h às 17h.</Alerta>}
      {painel.erro && !fechado && <Alerta tipo="aviso">Verificando a conexão com o sistema…</Alerta>}
      {erro && (
        <Alerta>
          {erro.codigo === 'FORA_EXPEDIENTE' ? 'Atendimento encerrado. O expediente é das 07h às 17h.' : mensagemErro(erro)}
          {erro.indisponivel && ' Procure a recepção. Se você acabou de tocar, aguarde antes de tentar novamente: sua senha pode ter sido gerada.'}
        </Alerta>
      )}
      <div className="totem-grid">
        {OPCOES.map((o) => (
          <button key={o.tipo} type="button" className={`totem-btn tipo-${o.tipo}`} disabled={carregando || fechado} onClick={() => emitir(o.tipo)}>
            <span className="totem-sigla" aria-hidden="true">{o.tipo}</span>
            <span className="totem-titulo">{o.titulo}</span>
            <span className="totem-desc">{o.desc}</span>
          </button>
        ))}
      </div>
      {carregando && <p role="status" className="lead">Gerando sua senha…</p>}
    </section>
  );
}
