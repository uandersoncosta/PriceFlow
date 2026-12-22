import { useEffect, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import useProducts from '../hooks/useProducts';
import { bulkApprove, exportProducts } from '../api/products.api';
import { getSuppliers } from '../api/suppliers.api';
import { errorMessage } from '../api/http';
import ProductFilters from '../components/products/ProductFilters';
import ProductTable from '../components/products/ProductTable';
import ProductReviewModal from '../components/products/ProductReviewModal';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';
import Pagination from '../components/common/Pagination';
import ConfirmDialog from '../components/common/ConfirmDialog';

const PAGE_SIZE = 20;
const EMPTY = { supplier_id: '', review_status: '', search: '', document_id: '', needs_review: false };

function download({ blob, filename }) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  URL.revokeObjectURL(url);
}

export default function ProductsPage() {
  const [searchParams] = useSearchParams();
  const [suppliers, setSuppliers] = useState([]);
  const [filters, setFilters] = useState(() => ({
    ...EMPTY,
    document_id: searchParams.get('document_id') || '',
    review_status: searchParams.get('review_status') || '',
    needs_review: searchParams.get('needs_review') === 'true',
  }));
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [page, setPage] = useState(1);
  const [sort, setSort] = useState({ by: 'product_name', dir: 'asc' });
  const [selected, setSelected] = useState(null);
  const [flash, setFlash] = useState(null);
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState(null);
  const [selectedIds, setSelectedIds] = useState(() => new Set());
  const [bulkConfirm, setBulkConfirm] = useState(false);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [bulkError, setBulkError] = useState(null);

  useEffect(() => {
    getSuppliers().then(setSuppliers).catch(() => {});
  }, []);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(filters.search), 350);
    return () => clearTimeout(t);
  }, [filters.search]);

  const queryParams = {};
  if (filters.supplier_id) queryParams.supplier_id = filters.supplier_id;
  if (filters.review_status) queryParams.review_status = filters.review_status;
  if (filters.document_id) queryParams.document_id = filters.document_id;
  if (filters.needs_review) queryParams.needs_review = true;
  if (debouncedSearch.trim()) queryParams.search = debouncedSearch.trim();

  const { data, loading, error, reload } = useProducts({
    ...queryParams,
    page,
    page_size: PAGE_SIZE,
    sort_by: sort.by,
    sort_dir: sort.dir,
  });

  function changeFilters(next) {
    setPage(1);
    setSelectedIds(new Set());
    setFilters(next);
  }

  function toggleSelect(id) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleSelectAll(ids, select) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      for (const id of ids) {
        if (select) next.add(id);
        else next.delete(id);
      }
      return next;
    });
  }

  async function confirmBulkApprove() {
    setBulkBusy(true);
    setBulkError(null);
    try {
      const reviewer = (localStorage.getItem('priceflow.reviewer') || '').trim() || 'anonymous';
      const res = await bulkApprove({ ids: Array.from(selectedIds), reviewer });
      setBulkConfirm(false);
      setSelectedIds(new Set());
      const skippedMsg = res.skipped_ids.length ? ` (${res.skipped_ids.length} ignorado(s) por já estarem revisados)` : '';
      setFlash(`${res.approved} registro(s) aprovado(s) em massa${skippedMsg}.`);
      reload();
    } catch (e) {
      setBulkConfirm(false);
      setBulkError(errorMessage(e));
    } finally {
      setBulkBusy(false);
    }
  }

  function onSort(col) {
    setPage(1);
    setSort((s) => (s.by === col ? { by: col, dir: s.dir === 'asc' ? 'desc' : 'asc' } : { by: col, dir: 'asc' }));
  }

  async function doExport(params, label) {
    setExporting(true);
    setExportError(null);
    try {
      download(await exportProducts(params));
      setFlash(`Exportação concluída (${label}).`);
    } catch (e) {
      setExportError(errorMessage(e));
    } finally {
      setExporting(false);
    }
  }

  const supplierName = suppliers.find((s) => String(s.id) === String(filters.supplier_id))?.name;

  return (
    <>
      <ProductFilters values={filters} suppliers={suppliers} onChange={changeFilters} onReset={() => changeFilters(EMPTY)} />

      <div className="d-flex flex-wrap justify-content-between align-items-center gap-2 mb-3">
        <div className="d-flex flex-wrap gap-2">
          <button type="button" className="btn btn-success btn-sm" disabled={exporting} onClick={() => doExport({}, 'todos os fornecedores')}>
            Exportar todos (Excel)
          </button>
          <button type="button" className="btn btn-outline-success btn-sm" disabled={exporting || !filters.supplier_id} onClick={() => doExport(queryParams, supplierName)} title={filters.supplier_id ? '' : 'Selecione um fornecedor no filtro'}>
            Exportar {supplierName ? `"${supplierName}"` : 'fornecedor selecionado'} com filtros atuais
          </button>
          {exporting && <span className="text-secondary small align-self-center">Gerando arquivo...</span>}
        </div>

        {selectedIds.size > 0 && (
          <div className="d-flex align-items-center gap-2 bg-white border rounded px-3 py-1">
            <span className="small fw-semibold">{selectedIds.size} selecionado(s)</span>
            <button type="button" className="btn btn-primary btn-sm" disabled={bulkBusy} onClick={() => setBulkConfirm(true)}>
              Aprovar selecionados
            </button>
            <button type="button" className="btn btn-outline-secondary btn-sm" disabled={bulkBusy} onClick={() => setSelectedIds(new Set())}>
              Limpar seleção
            </button>
          </div>
        )}
      </div>

      {flash && (
        <div className="alert alert-success alert-dismissible" role="status">
          {flash}
          <button type="button" className="btn-close" aria-label="Fechar" onClick={() => setFlash(null)} />
        </div>
      )}
      <ErrorMessage message={bulkError} />
      <ErrorMessage message={exportError} />
      <ErrorMessage message={error} onRetry={reload} />
      {loading && !data && <Loading />}
      {data && data.items.length === 0 && !loading && (
        <div className="alert alert-light border">Nenhum registro encontrado para os filtros informados.</div>
      )}
      {data && data.items.length > 0 && (
        <div style={{ opacity: loading ? 0.6 : 1 }}>
          <ProductTable
            items={data.items}
            sortBy={sort.by}
            sortDir={sort.dir}
            onSort={onSort}
            onOpen={setSelected}
            selectedIds={selectedIds}
            onToggleSelect={toggleSelect}
            onToggleSelectAll={toggleSelectAll}
          />
        </div>
      )}
      {data && <Pagination page={data.page} pages={data.pages} total={data.total} pageSize={data.page_size} onPage={setPage} />}

      {selected && (
        <ProductReviewModal
          productId={selected}
          onClose={() => setSelected(null)}
          onSaved={(msg) => {
            setSelected(null);
            setFlash(msg);
            reload();
          }}
        />
      )}
      <ConfirmDialog
        show={bulkConfirm}
        busy={bulkBusy}
        title="Aprovar registros em massa?"
        message={`Você está prestes a aprovar ${selectedIds.size} registro(s) selecionado(s). Cada aprovação será registrada no histórico de auditoria.`}
        confirmLabel="Aprovar todos"
        onConfirm={confirmBulkApprove}
        onCancel={() => setBulkConfirm(false)}
      />
    </>
  );
}
