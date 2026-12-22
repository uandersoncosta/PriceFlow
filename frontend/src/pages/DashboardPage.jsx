import { Link } from 'react-router-dom';
import { getDashboardSummary } from '../api/documents.api';
import useFetch from '../hooks/useFetch';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';

function Card({ label, value, variant = 'primary', to }) {
  const body = (
    <div className={`card h-100 border-${variant}`}>
      <div className="card-body">
        <div className="text-secondary small">{label}</div>
        <div className={`display-6 text-${variant}`}>{value ?? 0}</div>
      </div>
    </div>
  );
  return <div className="col-6 col-lg-4">{to ? <Link to={to} className="text-decoration-none">{body}</Link> : body}</div>;
}

export default function DashboardPage() {
  const { data, error, loading, reload } = useFetch(getDashboardSummary, 'dashboard');

  if (error) return <ErrorMessage message={error} onRetry={reload} />;
  if (loading || !data) return <Loading />;

  const byStatus = data.documents_by_status || {};
  const processed = (byStatus.COMPLETED || 0) + (byStatus.COMPLETED_WITH_REVIEW || 0);
  return (
    <div className="row g-3">
      <Card label="Fornecedores cadastrados" value={data.suppliers_total} to="/suppliers" />
      <Card label="Documentos processados" value={processed} variant="success" to="/documents" />
      <Card label="Documentos com falha" value={byStatus.FAILED} variant="danger" to="/documents" />
      <Card label="Produtos extraídos" value={data.items_total} to="/products" />
      <Card label="Aguardando conferência" value={data.items_pending_review} variant="warning" to="/products?review_status=PENDING&needs_review=true" />
      <Card label="Documentos em andamento" value={(byStatus.RECEIVED || 0) + (byStatus.PROCESSING || 0)} variant="secondary" to="/documents" />
    </div>
  );
}
