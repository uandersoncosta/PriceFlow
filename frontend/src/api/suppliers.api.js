import http from './http';

export async function getSuppliers(params) {
  const { data } = await http.get('/suppliers', { params });
  return data;
}

export async function createSupplier(payload) {
  const { data } = await http.post('/suppliers', payload);
  return data;
}
