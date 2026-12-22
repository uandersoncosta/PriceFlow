import { useCallback, useEffect, useRef, useState } from 'react';
import { errorMessage } from '../api/http';

/**
 * Busca assíncrona identificada por `key` (string). `loading` é derivado:
 * enquanto o resultado guardado não corresponde à chave atual. Mantém o
 * último dado enquanto recarrega.
 */
export default function useFetch(fetcher, key) {
  const [tick, setTick] = useState(0);
  const [result, setResult] = useState({ id: null, data: null, error: null });
  const fetcherRef = useRef(fetcher);
  useEffect(() => {
    fetcherRef.current = fetcher;
  });
  const id = `${key}#${tick}`;

  useEffect(() => {
    let cancelled = false;
    fetcherRef
      .current()
      .then((data) => !cancelled && setResult({ id, data, error: null }))
      .catch((e) => !cancelled && setResult((r) => ({ id, data: r.data, error: errorMessage(e) })));
    return () => {
      cancelled = true;
    };
  }, [id]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  const current = result.id === id;
  return {
    data: result.data,
    error: current ? result.error : null,
    loading: !current,
    reload,
  };
}
