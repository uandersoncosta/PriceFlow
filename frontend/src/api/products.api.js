import http from './http';

export async function getProducts(params) {
  const { data } = await http.get('/products', { params });
  return data;
}

export async function getProduct(productId) {
  const { data } = await http.get(`/products/${productId}`);
  return data;
}

export async function reviewProduct(productId, payload) {
  const { data } = await http.patch(`/products/${productId}/review`, payload);
  return data;
}

export async function bulkApprove(payload) {
  const { data } = await http.post('/products/review/bulk-approve', payload);
  return data;
}

export async function exportProducts(params) {
  const response = await http.get('/products/export', {
    params,
    responseType: 'blob',
    timeout: 120000,
  });
  const disposition = response.headers['content-disposition'] || '';
  const match = /filename="?([^";]+)"?/.exec(disposition);
  return { blob: response.data, filename: match ? match[1] : 'precos.xlsx' };
}
