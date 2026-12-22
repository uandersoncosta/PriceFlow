import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { getDocuments } from '../api/documents.api';
import { getSuppliers } from '../api/suppliers.api';
import useFetch from '../hooks/useFetch';
import ProcessingStatus from '../components/documents/ProcessingStatus';
import StatusBadge from '../components/common/StatusBadge';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import { formatDateTime } from '../utils/date';
import { DOCUMENT_STATUS } from '../utils/labels';

const PAGE_SIZE = 15;

export default function DocumentsPage() {
  const { id } = useParams();
  const [suppliers, setSuppliers] = useState([]);
  const [filters, setFilters] = useState({ supplier_id: '', status: '' });
  const [page, setPage] = useState(1);

  useEffect(() => {
    getSuppliers().then(setSuppliers).catch(() => {});
  }, []);

  const params = { page, page_size: PAGE_SIZE };
  if (filters.supplier_id) params.supplier_id = filters.supplier_id;
  if (filters.status) params.status = filters.status;
  const { data, error, loading, reload: load } = useFetch(() => getDocuments(params), JSON.stringify(params));

  const change = (patch) => {
    setPage(1);
    setFilters((f) => ({ ...f, ...patch }));
  };

  return (
    <>
      {id && <ProcessingStatus key={id} documentId={id} />}

      <div className="row g-2 mb-3">
        <div className="col-md-4">
          <label htmlFor="d-sup" className="form-label mb-1">Fornecedor</label>
          <select id="d-sup" className="form-select" value={filters.supplier_id} onChange={(e) => change({ supplier_id: e.target.value })}>
            <option value="">Todos</option>
            {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
        </div>
        <div className="col-md-4">
          <label htmlFor="d-st" className="form-label mb-1">Status</label>
          <select id="d-st" className="form-select" value={filters.status} onChange={(e) => change({ status: e.target.value })}>
            <option value="">Todos</option>
            {Object.entries(DOCUMENT_STATUS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
          </select>
        </div>
        <div className="col-md-4 d-flex align-items-end gap-2">
          <button type="button" className="btn btn-outline-secondary" onClick={load}>Atualizar</button>
          <Link to="/upload" className="btn btn-primary">Enviar novo PDF</Link>
        </div>
      </div>

      <ErrorMessage message={error} onRetry={load} />
      {loading && !data && <Loading />}
      {data && data.items.length === 0 && <div className="alert alert-light border">Nenhum documento encontrado.</div>}
      {data && data.items.length > 0 && (
        <div className="table-responsive bg-white border rounded">
          <table className="table table-hover align-middle mb-0">
            <thead className="table-light">
              <tr>
                <th scope="col">Arquivo</th>
                <th scope="col">Fornecedor</th>
                <th scope="col">Enviado em</th>
                <th scope="col">Status</th>
                <th scope="col" className="text-end">Registros</th>
                <th scope="col" className="text-end">Pendentes</th>
                <th scope="col">Erro</th>
                <th scope="col" />
              </tr>
            </thead>
            <tbody>
              {data.items.map((d) => (
                <tr key={d.id}>
                  <td className="text-break">{d.original_filename}</td>
                  <td>{d.supplier_name}</td>
                  <td className="text-nowrap">{formatDateTime(d.uploaded_at)}</td>
                  <td><StatusBadge status={d.status} /></td>
                  <td className="text-end">{d.total_items}</td>
                  <td className="text-end">{d.pending_review_items}</td>
                  <td className="small text-danger">{d.processing_error || ''}</td>
                  <td className="text-end text-nowrap">
                    <Link to={`/documents/${d.id}`} className="btn btn-sm btn-outline-secondary me-1">Status</Link>
                    {d.total_items > 0 && <Link to={`/products?document_id=${d.id}`} className="btn btn-sm btn-outline-primary">Registros</Link>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data && <Pagination page={data.page} pages={data.pages} total={data.total} pageSize={data.page_size} onPage={setPage} />}
    </>
  );
}
