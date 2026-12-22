export default function ProductFilters({ values, suppliers, onChange, onReset }) {
  const set = (patch) => onChange({ ...values, ...patch });
  return (
    <form
      className="row g-2 align-items-end mb-3"
      onSubmit={(e) => {
        e.preventDefault();
      }}
    >
      <div className="col-12 col-md-3">
        <label htmlFor="f-supplier" className="form-label mb-1">Fornecedor</label>
        <select id="f-supplier" className="form-select" value={values.supplier_id} onChange={(e) => set({ supplier_id: e.target.value })}>
          <option value="">Todos</option>
          {suppliers.map((s) => (
            <option key={s.id} value={s.id}>{s.name}</option>
          ))}
        </select>
      </div>
      <div className="col-6 col-md-2">
        <label htmlFor="f-status" className="form-label mb-1">Conferência</label>
        <select id="f-status" className="form-select" value={values.review_status} onChange={(e) => set({ review_status: e.target.value })}>
          <option value="">Todos</option>
          <option value="PENDING">Pendente</option>
          <option value="APPROVED">Aprovado</option>
          <option value="CORRECTED">Corrigido</option>
        </select>
      </div>
      <div className="col-12 col-md-3">
        <label htmlFor="f-search" className="form-label mb-1">Buscar produto ou código</label>
        <input id="f-search" type="search" className="form-control" value={values.search} onChange={(e) => set({ search: e.target.value })} placeholder="Ex.: JAT-02" />
      </div>
      <div className="col-6 col-md-2">
        <label htmlFor="f-doc" className="form-label mb-1">Documento (ID)</label>
        <input id="f-doc" type="number" min="1" className="form-control" value={values.document_id} onChange={(e) => set({ document_id: e.target.value })} />
      </div>
      <div className="col-12 col-md-2 d-flex flex-column gap-1">
        <div className="form-check">
          <input id="f-flag" type="checkbox" className="form-check-input" checked={values.needs_review} onChange={(e) => set({ needs_review: e.target.checked })} />
          <label htmlFor="f-flag" className="form-check-label">Somente sinalizados</label>
        </div>
        <button type="button" className="btn btn-sm btn-outline-secondary" onClick={onReset}>Limpar filtros</button>
      </div>
    </form>
  );
}
