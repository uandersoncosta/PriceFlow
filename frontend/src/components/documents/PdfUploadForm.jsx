import { useRef, useState } from 'react';
import { uploadDocument } from '../../api/documents.api';
import { errorMessage } from '../../api/http';
import { formatFileSize } from '../../utils/date';
import ErrorMessage from '../common/ErrorMessage';

const MAX_MB = 20;

export default function PdfUploadForm({ suppliers, onUploaded }) {
  const [supplierId, setSupplierId] = useState('');
  const [file, setFile] = useState(null);
  const [progress, setProgress] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);
  const lock = useRef(false);

  function pick(e) {
    const f = e.target.files?.[0];
    setError(null);
    if (!f) return;
    if (!f.name.toLowerCase().endsWith('.pdf') || (f.type && f.type !== 'application/pdf')) {
      setError('Selecione um arquivo PDF.');
      e.target.value = '';
      return;
    }
    if (f.size === 0) {
      setError('O arquivo selecionado está vazio.');
      e.target.value = '';
      return;
    }
    if (f.size > MAX_MB * 1024 * 1024) {
      setError(`O arquivo excede ${MAX_MB} MB.`);
      e.target.value = '';
      return;
    }
    setFile(f);
  }

  function remove() {
    setFile(null);
    if (inputRef.current) inputRef.current.value = '';
  }

  async function submit(e) {
    e.preventDefault();
    if (lock.current) return; // evita envio duplicado por clique repetido
    if (!supplierId) return setError('Selecione um fornecedor.');
    if (!file) return setError('Selecione um arquivo PDF.');
    lock.current = true;
    setSubmitting(true);
    setError(null);
    setProgress(0);
    try {
      const res = await uploadDocument(supplierId, file, setProgress);
      onUploaded(res);
    } catch (err) {
      setError(errorMessage(err));
      lock.current = false;
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={submit} className="bg-white border rounded p-4" style={{ maxWidth: 640 }} noValidate>
      <div className="mb-3">
        <label htmlFor="u-supplier" className="form-label">Fornecedor *</label>
        <select id="u-supplier" className="form-select" value={supplierId} onChange={(e) => setSupplierId(e.target.value)} disabled={submitting} required>
          <option value="">Selecione...</option>
          {suppliers.filter((s) => s.is_active).map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
        {suppliers.length === 0 && <div className="form-text">Nenhum fornecedor cadastrado. Cadastre um na tela Fornecedores.</div>}
      </div>

      <div className="mb-3">
        <label htmlFor="u-file" className="form-label">Arquivo PDF *</label>
        <input id="u-file" ref={inputRef} type="file" accept="application/pdf,.pdf" className="form-control" onChange={pick} disabled={submitting} />
        {file && (
          <div className="d-flex justify-content-between align-items-center mt-2 small border rounded px-2 py-1">
            <span className="text-break">{file.name} ({formatFileSize(file.size)})</span>
            <button type="button" className="btn btn-sm btn-outline-danger ms-2" onClick={remove} disabled={submitting}>
              Remover
            </button>
          </div>
        )}
      </div>

      {submitting && (
        <div className="mb-3" aria-live="polite">
          <div className="progress" role="progressbar" aria-valuenow={progress} aria-valuemin="0" aria-valuemax="100">
            <div className="progress-bar" style={{ width: `${progress}%` }}>{progress}%</div>
          </div>
          <small className="text-secondary">Enviando arquivo...</small>
        </div>
      )}

      <ErrorMessage message={error} />
      <button type="submit" className="btn btn-primary" disabled={submitting}>
        {submitting ? 'Enviando...' : 'Enviar PDF'}
      </button>
    </form>
  );
}
