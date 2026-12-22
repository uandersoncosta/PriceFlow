import { DOCUMENT_STATUS, REVIEW_STATUS } from '../../utils/labels';

const MAPS = { document: DOCUMENT_STATUS, review: REVIEW_STATUS };

/** Status sempre com texto (não somente cor). */
export default function StatusBadge({ status, type = 'document' }) {
  const info = MAPS[type]?.[status] || { label: status || '—', variant: 'secondary' };
  const dark = info.variant === 'warning' ? 'text-dark' : '';
  return <span className={`badge text-bg-${info.variant} ${dark}`}>{info.label}</span>;
}
