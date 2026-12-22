import http from './http';

export async function uploadDocument(supplierId, file, onProgress) {
  const formData = new FormData();
  formData.append('supplier_id', supplierId);
  formData.append('file', file);
  // Sem Content-Type manual: o navegador define o boundary multipart.
  const { data } = await http.post('/documents', formData, {
    timeout: 120000,
    onUploadProgress: (e) => {
      if (onProgress && e.total) onProgress(Math.round((e.loaded * 100) / e.total));
    },
  });
  return data;
}

export async function getDocument(documentId) {
  const { data } = await http.get(`/documents/${documentId}`);
  return data;
}

export async function getDocuments(params) {
  const { data } = await http.get('/documents', { params });
  return data;
}

export async function getDashboardSummary() {
  const { data } = await http.get('/dashboard/summary');
  return data;
}
