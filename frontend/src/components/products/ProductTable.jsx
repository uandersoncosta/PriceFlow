import StatusBadge from '../common/StatusBadge';
import { formatCurrency } from '../../utils/currency';
import { PRICE_STATUS } from '../../utils/labels';
import styles from './ProductTable.module.css';

const COLUMNS = [
  { key: 'supplier', label: 'Fornecedor', sort: 'supplier' },
  { key: 'code', label: 'Código', sort: 'product_code' },
  { key: 'name', label: 'Produto', sort: 'product_name' },
  { key: 'variation', label: 'Variação', sort: 'variation' },
  { key: 'price', label: 'Preço', sort: 'price', className: 'text-end' },
  { key: 'notes', label: 'Observação' },
  { key: 'status', label: 'Conferência', sort: 'review_status' },
  { key: 'action', label: '' },
];

export default function ProductTable({
  items,
  sortBy,
  sortDir,
  onSort,
  onOpen,
  selectedIds = new Set(),
  onToggleSelect,
  onToggleSelectAll,
}) {
  const arrow = (col) => (sortBy === col ? (sortDir === 'asc' ? ' ▲' : ' ▼') : '');
  const ariaSort = (col) => (sortBy === col ? (sortDir === 'asc' ? 'ascending' : 'descending') : 'none');

  const selectable = items.filter((p) => p.review_status === 'PENDING');
  const allSelected = selectable.length > 0 && selectable.every((p) => selectedIds.has(p.id));
  const someSelected = selectable.some((p) => selectedIds.has(p.id));

  return (
    <div className="table-responsive bg-white border rounded">
      <table className="table table-hover align-middle mb-0">
        <thead className="table-light">
          <tr>
            {onToggleSelect && (
              <th scope="col" style={{ width: 40 }} className="text-center">
                <input
                  type="checkbox"
                  className="form-check-input"
                  aria-label="Selecionar todos os pendentes desta página"
                  checked={allSelected}
                  ref={(el) => {
                    if (el) el.indeterminate = someSelected && !allSelected;
                  }}
                  disabled={selectable.length === 0}
                  onChange={() => onToggleSelectAll?.(selectable.map((p) => p.id), !allSelected)}
                />
              </th>
            )}
            {COLUMNS.map((c) => (
              <th key={c.key} scope="col" className={c.className} aria-sort={c.sort ? ariaSort(c.sort) : undefined}>
                {c.sort ? (
                  <button type="button" className={styles.sortBtn} onClick={() => onSort(c.sort)}>
                    {c.label}{arrow(c.sort)}
                  </button>
                ) : (
                  c.label
                )}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.map((p) => {
            const flagged = p.needs_review && p.review_status === 'PENDING';
            const canSelect = p.review_status === 'PENDING';
            const checked = selectedIds.has(p.id);
            return (
              <tr key={p.id} className={flagged ? styles.flagged : undefined}>
                {onToggleSelect && (
                  <td className="text-center">
                    <input
                      type="checkbox"
                      className="form-check-input"
                      aria-label={`Selecionar ${p.product_name}`}
                      checked={checked}
                      disabled={!canSelect}
                      title={canSelect ? 'Selecionar para aprovação em massa' : 'Item já revisado'}
                      onChange={() => onToggleSelect(p.id)}
                    />
                  </td>
                )}
                <td>{p.supplier_name}</td>
                <td>{p.product_code || '—'}</td>
                <td>
                  {p.product_name}
                  {flagged && <span className="badge text-bg-warning text-dark ms-2" title={p.review_reason || ''}>⚠ Conferir</span>}
                </td>
                <td>{p.variation || '—'}</td>
                <td className="text-end text-nowrap">
                  {p.price !== null ? formatCurrency(p.price) : <span className="text-secondary">{PRICE_STATUS[p.price_status] || '—'}</span>}
                </td>
                <td className={styles.notes}>{p.price_condition || p.notes || '—'}</td>
                <td><StatusBadge type="review" status={p.review_status} /></td>
                <td className="text-end">
                  <button type="button" className="btn btn-sm btn-outline-primary" onClick={() => onOpen(p.id)}>
                    {flagged ? 'Conferir' : 'Detalhes'}
                  </button>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
