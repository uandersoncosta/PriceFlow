import { useState } from 'react';
import { createSupplier, getSuppliers } from '../api/suppliers.api';
import { errorMessage } from '../api/http';
import useFetch from '../hooks/useFetch';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';
import { formatDateTime } from '../utils/date';

function formatCnpj(v) {
  if (!v) return '—';
  return v.replace(/^(\d{2})(\d{3})(\d{3})(\d{4})(\d{2})$/, '$1.$2.$3/$4-$5');
}

export default function SuppliersPage() {
  const { data, error, loading, reload: load } = useFetch(() => getSuppliers(), 'suppliers');
  const suppliers = data || [];
  const [name, setName] = useState('');
  const [taxId, setTaxId] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState(null);
  const [success, setSuccess] = useState(null);

  async function submit(e) {
    e.preventDefault();
    setFormError(null);
    setSuccess(null);
    if (name.trim().length < 2) return setFormError('Informe o nome do fornecedor.');
    const digits = taxId.replace(/\D/g, '');
    if (taxId && digits.length !== 14) return setFormError('CNPJ deve conter 14 dígitos.');
    setSaving(true);
    try {
      const s = await createSupplier({ name: name.trim(), tax_id: digits || null });
      setSuccess(`Fornecedor "${s.name}" cadastrado.`);
      setName('');
      setTaxId('');
      load();
    } catch (err) {
      setFormError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="row g-4">
      <div className="col-lg-4">
        <form onSubmit={submit} className="bg-white border rounded p-3" noValidate>
          <h2 className="h6 mb-3">Novo fornecedor</h2>
          <div className="mb-2">
            <label htmlFor="s-name" className="form-label mb-1">Nome *</label>
            <input id="s-name" className="form-control" value={name} onChange={(e) => setName(e.target.value)} maxLength={200} required />
          </div>
          <div className="mb-3">
            <label htmlFor="s-cnpj" className="form-label mb-1">CNPJ (opcional)</label>
            <input id="s-cnpj" className="form-control" value={taxId} onChange={(e) => setTaxId(e.target.value)} placeholder="00.000.000/0000-00" />
          </div>
          <ErrorMessage message={formError} />
          {success && <div className="alert alert-success py-2" role="status">{success}</div>}
          <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Salvando...' : 'Cadastrar'}</button>
        </form>
      </div>
      <div className="col-lg-8">
        <ErrorMessage message={error} onRetry={load} />
        {loading && !data && <Loading />}
        {data && !error && suppliers.length === 0 && <div className="alert alert-light border">Nenhum fornecedor cadastrado.</div>}
        {suppliers.length > 0 && (
          <div className="table-responsive bg-white border rounded">
            <table className="table align-middle mb-0">
              <thead className="table-light">
                <tr><th scope="col">Nome</th><th scope="col">CNPJ</th><th scope="col">Situação</th><th scope="col">Cadastro</th></tr>
              </thead>
              <tbody>
                {suppliers.map((s) => (
                  <tr key={s.id}>
                    <td>{s.name}</td>
                    <td>{formatCnpj(s.tax_id)}</td>
                    <td><span className={`badge text-bg-${s.is_active ? 'success' : 'secondary'}`}>{s.is_active ? 'Ativo' : 'Inativo'}</span></td>
                    <td>{formatDateTime(s.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
