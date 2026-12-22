export const DOCUMENT_STATUS = {
  RECEIVED: { label: 'Recebido', variant: 'secondary' },
  PROCESSING: { label: 'Processando', variant: 'primary' },
  COMPLETED: { label: 'Concluído', variant: 'success' },
  COMPLETED_WITH_REVIEW: { label: 'Concluído com pendências', variant: 'warning' },
  FAILED: { label: 'Falhou', variant: 'danger' },
};

export const REVIEW_STATUS = {
  PENDING: { label: 'Pendente', variant: 'warning' },
  APPROVED: { label: 'Aprovado', variant: 'success' },
  CORRECTED: { label: 'Corrigido', variant: 'info' },
};

export const PRICE_STATUS = {
  AVAILABLE: 'Disponível',
  ON_REQUEST: 'Sob consulta',
  NOT_OFFERED: 'Não oferecido',
};

export const STAGE_LABELS = {
  EXTRACTING: 'Extraindo texto e tabelas do PDF',
  INTERPRETING: 'Interpretando com IA',
  VALIDATING: 'Validando regras',
  PERSISTING: 'Salvando dados',
};

export const IN_PROGRESS = ['RECEIVED', 'PROCESSING'];
