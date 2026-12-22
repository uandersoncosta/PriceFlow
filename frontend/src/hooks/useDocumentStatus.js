import { useEffect, useState } from 'react';
import { getDocument } from '../api/documents.api';
import { errorMessage } from '../api/http';
import { IN_PROGRESS } from '../utils/labels';

/** Consulta o documento e repete (polling) enquanto ele estiver em processamento. */
export default function useDocumentStatus(documentId, intervalMs = 3000) {
  const [state, setState] = useState({ id: null, document: null, error: null });

  useEffect(() => {
    if (!documentId) return undefined;
    let cancelled = false;
    let timer;

    async function poll() {
      try {
        const doc = await getDocument(documentId);
        if (cancelled) return;
        setState({ id: documentId, document: doc, error: null });
        if (IN_PROGRESS.includes(doc.status)) timer = setTimeout(poll, intervalMs);
      } catch (e) {
        if (cancelled) return;
        setState((s) => ({ id: documentId, document: s.id === documentId ? s.document : null, error: errorMessage(e) }));
        if (e?.response?.status !== 404) timer = setTimeout(poll, intervalMs * 2);
      }
    }
    poll();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [documentId, intervalMs]);

  const current = state.id === documentId;
  return {
    document: current ? state.document : null,
    error: current ? state.error : null,
    loading: Boolean(documentId) && !current,
  };
}
