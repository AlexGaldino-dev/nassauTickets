import { useEffect, useRef, useState } from 'react';

/** Consulta periódica com backoff exponencial em falhas (até 30 s) e sem sobreposição de requisições. */
export function usePolling(fn, intervalo, ativo = true) {
  const [estado, setEstado] = useState({ data: null, erro: null, em: null });
  const ref = useRef(fn);
  ref.current = fn;
  useEffect(() => {
    if (!ativo) return undefined;
    let parar = false;
    let timer;
    let falhas = 0;
    const ciclo = async () => {
      try {
        const data = await ref.current();
        if (parar) return;
        falhas = 0;
        setEstado({ data, erro: null, em: new Date() });
      } catch (erro) {
        if (parar) return;
        falhas += 1;
        setEstado((s) => ({ ...s, erro }));
      }
      if (!parar) timer = setTimeout(ciclo, Math.min(intervalo * 2 ** falhas, 30000));
    };
    ciclo();
    return () => { parar = true; clearTimeout(timer); };
  }, [intervalo, ativo]);
  return estado;
}

export function useAgora(ms = 1000) {
  const [agora, setAgora] = useState(Date.now());
  useEffect(() => {
    const t = setInterval(() => setAgora(Date.now()), ms);
    return () => clearInterval(t);
  }, [ms]);
  return agora;
}
