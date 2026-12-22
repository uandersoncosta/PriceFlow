import { Link } from 'react-router-dom';
import useDocumentStatus from '../../hooks/useDocumentStatus';
import StatusBadge from '../common/StatusBadge';
import Loading from '../common/Loading';
import ErrorMessage from '../common/ErrorMessage';
import { IN_PROGRESS, STAGE_LABELS } from '../../utils/labels';
import { formatDateTime } from '../../utils/date';

export default function ProcessingStatus({ documentId }) {
  const { document: doc, error, loading } = useDocumentStatus(documentId);

  if (loading && !doc) return <Loading text="Consultando documento..." />;
  if (!doc) return <ErrorMessage message={error} />;

  const running = IN_PROGRESS.includes(doc.status);
  return (
    <section className="bg-white border rounded p-3 mb-4" aria-live="polite">
      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2">
        <div>
          <div className="text-secondary small">Documento #{doc.id}</div>
          <h2 className="h5 mb-0 text-break">{doc.original_filename}</h2>
          <div className="small text-secondary">{doc.supplier_name} · enviado em {formatDateTime(doc.uploaded_at)}</div>
        </div>
        <StatusBadge status={doc.status} />
      </div>

      {running && (
        <div className="mt-3">
          <div className="progress" style={{ height: 8 }}>
            <div className="progress-bar progress-bar-striped progress-bar-animated w-100" />
          </div>
          <small className="text-secondary">
            {STAGE_LABELS[doc.progress_stage] || 'Aguardando início do processamento'}...
          </small>
        </div>
      )}

      {doc.status === 'FAILED' && (
        <div className="alert alert-danger mt-3 mb-0">
          <strong>Falha no processamento:</strong> {doc.processing_error || 'erro não especificado.'}
        </div>
      )}

      {(doc.status === 'COMPLETED' || doc.status === 'COMPLETED_WITH_REVIEW') && (
        <div className="mt-3">
          <p className="mb-2">
            {doc.total_items} registro(s) extraído(s)
            {doc.page_count ? ` em ${doc.page_count} página(s)` : ''}; {doc.pending_review_items} aguardando conferência.
          </p>
          <Link to={`/products?document_id=${doc.id}`} className="btn btn-sm btn-primary">Ver registros do documento</Link>
        </div>
      )}

      {doc.warnings?.length > 0 && (
        <details className="mt-3 small">
          <summary>{doc.warnings.length} aviso(s) do processamento</summary>
          <ul className="mb-0">{doc.warnings.map((w) => <li key={w}>{w}</li>)}</ul>
        </details>
      )}
      {error && <ErrorMessage message={error} />}
    </section>
  );
}
