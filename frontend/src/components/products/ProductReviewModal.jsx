import { useEffect, useState } from 'react';
import { getProduct, reviewProduct } from '../../api/products.api';
import { errorMessage } from '../../api/http';
import { formatCurrency, parsePriceInput } from '../../utils/currency';
import { formatDate, formatDateTime } from '../../utils/date';
import { PRICE_STATUS } from '../../utils/labels';
import Loading from '../common/Loading';
import ErrorMessage from '../common/ErrorMessage';
import StatusBadge from '../common/StatusBadge';
import ConfirmDialog from '../common/ConfirmDialog';
import styles from './ProductReviewModal.module.css';

function ValueBlock({ title, value, hint }) {
  if (!value) return null;
  return (
    <div className={styles.valueBlock}>
      <div className="fw-semibold small text-uppercase text-secondary">{title}</div>
      {hint && <div className="small text-secondary">{hint}</div>}
      <dl className="mb-0 small">
        <dt>Código</dt><dd>{value.product_code || '—'}</dd>
        <dt>Produto</dt><dd>{value.product_name}</dd>
        <dt>Variação</dt><dd>{value.variation || '—'}</dd>
        <dt>Preço</dt>
        <dd>{value.price !== null && value.price !== undefined ? formatCurrency(value.price) : PRICE_STATUS[value.price_status] || '—'}</dd>
        <dt>Observação</dt><dd className="text-break">{value.notes || '—'}</dd>
      </dl>
    </div>
  );
}

export default function ProductReviewModal({ productId, onClose, onSaved }) {
  const [item, setItem] = useState(null);
  const [loadError, setLoadError] = useState(null);
  const [mode, setMode] = useState('APPROVE');
  const [form, setForm] = useState({});
  const [note, setNote] = useState('');
  const [reviewer, setReviewer] = useState(() => localStorage.getItem('priceflow.reviewer') || '');
  const [saving, setSaving] = useState(false);
  const [saveError, setSaveError] = useState(null);
  const [confirm, setConfirm] = useState(false);

  useEffect(() => {
    let cancelled = false;
    getProduct(productId)
      .then((d) => {
        if (cancelled) return;
        setItem(d);
        setForm({
          product_code: d.product_code || '',
          product_name: d.product_name,
          variation: d.variation || '',
          price: d.price !== null ? String(d.price).replace('.', ',') : '',
          notes: d.notes || '',
        });
      })
      .catch((e) => !cancelled && setLoadError(errorMessage(e)));
    return () => {
      cancelled = true;
    };
  }, [productId]);

  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));

  function buildPayload() {
    const base = { reviewer: reviewer.trim() || 'anonymous' };
    if (mode === 'APPROVE') return { ...base, action: 'APPROVE', review_note: note.trim() || null };
    const payload = { ...base, action: 'CORRECT', review_note: note.trim() };
    if (form.product_code !== (item.product_code || '')) payload.product_code = form.product_code.trim() || null;
    if (form.product_name !== item.product_name) payload.product_name = form.product_name.trim();
    if (form.variation !== (item.variation || '')) payload.variation = form.variation.trim() || null;
    if (form.notes !== (item.notes || '')) payload.notes = form.notes;
    const original = item.price !== null ? String(item.price).replace('.', ',') : '';
    if (form.price !== original) payload.price = parsePriceInput(form.price);
    return payload;
  }

  function validate() {
    if (mode === 'APPROVE') return null;
    if (!form.product_name.trim()) return 'Informe o nome do produto.';
    if (form.price.trim() && Number.isNaN(parsePriceInput(form.price))) return 'Preço inválido. Use o formato 1.234,56.';
    if (!note.trim()) return 'Informe o motivo da correção.';
    const p = buildPayload();
    if (Object.keys(p).filter((k) => !['action', 'review_note', 'reviewer'].includes(k)).length === 0) {
      return 'Altere ao menos um campo para registrar uma correção.';
    }
    return null;
  }

  function requestSave() {
    const problem = validate();
    if (problem) {
      setSaveError(problem);
      return;
    }
    setSaveError(null);
    setConfirm(true);
  }

  async function save() {
    setSaving(true);
    try {
      localStorage.setItem('priceflow.reviewer', reviewer.trim());
      await reviewProduct(productId, buildPayload());
      onSaved(mode === 'APPROVE' ? 'Registro aprovado.' : 'Correção registrada com histórico de auditoria.');
    } catch (e) {
      setConfirm(false);
      setSaveError(errorMessage(e));
    } finally {
      setSaving(false);
    }
  }

  const loading = !item && !loadError;
  const first = item?.reviews?.[0];
  const original = item && (first ? first.previous_value : item);
  const extra = item?.extracted_data || {};
  const reviewed = item && item.review_status !== 'PENDING';

  return (
    <>
      <div className="modal d-block" tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby="review-title">
        <div className="modal-dialog modal-xl modal-dialog-scrollable">
          <div className="modal-content">
            <div className="modal-header">
              <h2 className="modal-title fs-5" id="review-title">Detalhe e conferência do registro</h2>
              <button type="button" className="btn-close" aria-label="Fechar" onClick={onClose} />
            </div>
            <div className="modal-body">
              {loading && <Loading />}
              <ErrorMessage message={loadError} />
              {item && (
                <div className="row g-4">
                  <div className="col-lg-7">
                    <div className="d-flex align-items-center gap-2 mb-3">
                      <h3 className="h5 mb-0">{item.product_name}</h3>
                      <StatusBadge type="review" status={item.review_status} />
                    </div>

                    {item.needs_review && item.review_reason && (
                      <div className="alert alert-warning py-2">
                        <strong>Motivo da sinalização:</strong> {item.review_reason}
                      </div>
                    )}

                    <div className="row g-3 mb-3">
                      <div className="col-sm-6">
                        <ValueBlock
                          title="Valor extraído (original)"
                          value={original}
                          hint={extra.price_text ? `Texto impresso do preço: "${extra.price_text}"` : null}
                        />
                      </div>
                      <div className="col-sm-6">
                        {reviewed ? (
                          <ValueBlock title="Valor validado" value={item} hint={item.review_status === 'CORRECTED' ? 'Corrigido por revisão humana' : 'Aprovado sem alteração'} />
                        ) : (
                          <div className={`${styles.valueBlock} text-secondary small`}>
                            <div className="fw-semibold text-uppercase">Valor validado</div>
                            Ainda não revisado.
                          </div>
                        )}
                      </div>
                    </div>

                    {extra.printed_price && (
                      <div className="alert alert-info py-2 small">
                        Preço impresso na tabela: {formatCurrency(extra.printed_price)}. A seção de correções da
                        edição indica {formatCurrency(item.price)}.
                      </div>
                    )}

                    <dl className="row small mb-3">
                      <dt className="col-sm-4">Fornecedor</dt><dd className="col-sm-8">{item.supplier_name}</dd>
                      <dt className="col-sm-4">Documento</dt>
                      <dd className="col-sm-8">#{item.document_id} — {item.original_filename}</dd>
                      <dt className="col-sm-4">Tabela / vigência</dt>
                      <dd className="col-sm-8">{item.table_number || '—'} / {formatDate(item.valid_from)}</dd>
                      <dt className="col-sm-4">Página do PDF</dt><dd className="col-sm-8">{item.source_page || '—'}</dd>
                      <dt className="col-sm-4">Confiança da IA</dt>
                      <dd className="col-sm-8">{item.confidence !== null && item.confidence !== undefined ? `${Math.round(item.confidence * 100)}%` : '—'}</dd>
                      {item.price_condition && (<><dt className="col-sm-4">Condição</dt><dd className="col-sm-8">{item.price_condition}</dd></>)}
                    </dl>

                    <div>
                      <div className="fw-semibold small text-uppercase text-secondary">Evidência de origem</div>
                      {item.source_text ? <pre className={styles.evidence}>{item.source_text}</pre> : <p className="small text-secondary">Evidência não disponível.</p>}
                    </div>

                    {item.reviews.length > 0 && (
                      <div className="mt-3">
                        <div className="fw-semibold small text-uppercase text-secondary mb-1">Histórico de revisões</div>
                        <ul className="list-group list-group-flush small">
                          {item.reviews.map((r) => (
                            <li key={r.id} className="list-group-item px-0">
                              <strong>{r.action === 'APPROVE' ? 'Aprovado' : 'Corrigido'}</strong> por {r.reviewer} em {formatDateTime(r.reviewed_at)}
                              {r.review_note && <div className="text-secondary">“{r.review_note}”</div>}
                              {r.action === 'CORRECT' && r.corrected_value && (
                                <div className="text-secondary">
                                  Preço: {r.previous_value.price !== null ? formatCurrency(r.previous_value.price) : '—'} → {r.corrected_value.price !== null ? formatCurrency(r.corrected_value.price) : '—'}
                                </div>
                              )}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>

                  <div className="col-lg-5">
                    <div className={styles.formPanel}>
                      <h3 className="h6">Conferência</h3>
                      <div className="btn-group w-100 mb-3" role="group" aria-label="Tipo de revisão">
                        <input type="radio" className="btn-check" name="mode" id="m-approve" checked={mode === 'APPROVE'} onChange={() => setMode('APPROVE')} />
                        <label className="btn btn-outline-success" htmlFor="m-approve">Aprovar sem alteração</label>
                        <input type="radio" className="btn-check" name="mode" id="m-correct" checked={mode === 'CORRECT'} onChange={() => setMode('CORRECT')} />
                        <label className="btn btn-outline-primary" htmlFor="m-correct">Corrigir</label>
                      </div>

                      {mode === 'CORRECT' && (
                        <>
                          <div className="mb-2">
                            <label htmlFor="r-code" className="form-label mb-1">Código</label>
                            <input id="r-code" className="form-control" value={form.product_code} onChange={(e) => set('product_code', e.target.value)} />
                          </div>
                          <div className="mb-2">
                            <label htmlFor="r-name" className="form-label mb-1">Produto</label>
                            <input id="r-name" className="form-control" value={form.product_name} onChange={(e) => set('product_name', e.target.value)} />
                          </div>
                          <div className="mb-2">
                            <label htmlFor="r-var" className="form-label mb-1">Variação</label>
                            <input id="r-var" className="form-control" value={form.variation} onChange={(e) => set('variation', e.target.value)} />
                          </div>
                          <div className="mb-2">
                            <label htmlFor="r-price" className="form-label mb-1">Preço (R$)</label>
                            <input id="r-price" className="form-control" inputMode="decimal" placeholder="1.234,56" value={form.price} onChange={(e) => set('price', e.target.value)} />
                          </div>
                          <div className="mb-2">
                            <label htmlFor="r-notes" className="form-label mb-1">Observação</label>
                            <textarea id="r-notes" rows={2} className="form-control" value={form.notes} onChange={(e) => set('notes', e.target.value)} />
                          </div>
                        </>
                      )}

                      <div className="mb-2">
                        <label htmlFor="r-note" className="form-label mb-1">
                          {mode === 'CORRECT' ? 'Motivo da correção (obrigatório)' : 'Comentário (opcional)'}
                        </label>
                        <textarea id="r-note" rows={2} className="form-control" value={note} onChange={(e) => setNote(e.target.value)} required={mode === 'CORRECT'} />
                      </div>
                      <div className="mb-3">
                        <label htmlFor="r-rev" className="form-label mb-1">Responsável</label>
                        <input id="r-rev" className="form-control" placeholder="Seu nome" value={reviewer} onChange={(e) => setReviewer(e.target.value)} />
                      </div>
                      <ErrorMessage message={saveError} />
                      <button type="button" className="btn btn-primary w-100" onClick={requestSave} disabled={saving}>
                        {mode === 'APPROVE' ? 'Aprovar registro' : 'Salvar correção'}
                      </button>
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
      <div className="modal-backdrop show" />
      <ConfirmDialog
        show={confirm}
        busy={saving}
        title={mode === 'APPROVE' ? 'Aprovar registro?' : 'Salvar correção?'}
        message={
          mode === 'APPROVE'
            ? 'O registro será marcado como aprovado, com seu nome no histórico.'
            : 'O valor original extraído será preservado no histórico de auditoria.'
        }
        confirmLabel="Confirmar"
        onConfirm={save}
        onCancel={() => setConfirm(false)}
      />
    </>
  );
}
