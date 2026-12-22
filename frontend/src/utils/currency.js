const brl = new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' });

/** Formata valor numérico (ou string decimal da API) como R$ 1.234,56. */
export function formatCurrency(value) {
  if (value === null || value === undefined || value === '') return '—';
  const n = Number(value);
  return Number.isFinite(n) ? brl.format(n) : '—';
}

/** Converte entrada do usuário ("1.389,00" ou "1389.00") em string decimal "1389.00". */
export function parsePriceInput(text) {
  let s = String(text ?? '').replace(/R\$|\s/g, '');
  if (!s) return null;
  if (s.includes(',')) s = s.replace(/\./g, '').replace(',', '.');
  else if (/^\d{1,3}(\.\d{3})+$/.test(s)) s = s.replace(/\./g, '');
  if (!/^\d+(\.\d{1,2})?$/.test(s)) return NaN;
  return Number(s).toFixed(2);
}
