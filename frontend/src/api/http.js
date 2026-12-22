import axios from 'axios';

const http = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1',
  timeout: 30000,
});

const STATUS_MESSAGES = {
  400: 'Requisição inválida.',
  404: 'Registro não encontrado.',
  409: 'Conflito: o registro já existe.',
  413: 'Arquivo acima do limite permitido.',
  429: 'Muitas requisições ou limite de processamento atingido. Tente novamente em instantes.',
};

/** Converte erros do Axios em mensagens úteis, sem detalhes internos. */
export function friendlyError(error) {
  if (!error?.response) {
    if (error?.code === 'ECONNABORTED') return 'A requisição demorou demais. Tente novamente.';
    return 'Não foi possível conectar à API. Verifique se o servidor está em execução.';
  }
  const { status, data } = error.response;
  const detail = data?.detail;
  if (status === 422 && Array.isArray(detail)) {
    return detail
      .map((d) => {
        const field = Array.isArray(d.loc) ? d.loc.filter((p) => p !== 'body').join('.') : '';
        return field ? `${field}: ${d.msg}` : d.msg;
      })
      .join('; ');
  }
  if (typeof detail === 'string' && status < 500) return detail;
  if (status >= 500) return 'Erro interno do servidor. Tente novamente mais tarde.';
  return STATUS_MESSAGES[status] || 'Não foi possível concluir a operação.';
}

http.interceptors.response.use(
  (r) => r,
  (error) => {
    error.friendlyMessage = friendlyError(error);
    return Promise.reject(error);
  },
);

export function errorMessage(error) {
  return error?.friendlyMessage || friendlyError(error);
}

export default http;
