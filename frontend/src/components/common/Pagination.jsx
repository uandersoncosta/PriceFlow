export default function Pagination({ page, pages, total, pageSize, onPage }) {
  if (!total) return null;
  const from = (page - 1) * pageSize + 1;
  const to = Math.min(page * pageSize, total);
  return (
    <nav className="d-flex justify-content-between align-items-center mt-3" aria-label="Paginação">
      <small className="text-secondary">
        {from}–{to} de {total}
      </small>
      <div className="btn-group">
        <button type="button" className="btn btn-sm btn-outline-secondary" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          Anterior
        </button>
        <span className="btn btn-sm btn-light disabled">
          Página {page} de {pages}
        </span>
        <button type="button" className="btn btn-sm btn-outline-secondary" disabled={page >= pages} onClick={() => onPage(page + 1)}>
          Próxima
        </button>
      </div>
    </nav>
  );
}
