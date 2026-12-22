import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getSuppliers } from '../api/suppliers.api';
import useFetch from '../hooks/useFetch';
import PdfUploadForm from '../components/documents/PdfUploadForm';
import Loading from '../components/common/Loading';
import ErrorMessage from '../components/common/ErrorMessage';

export default function UploadPage() {
  const navigate = useNavigate();
  const { data, error, loading } = useFetch(() => getSuppliers(), 'suppliers');
  const suppliers = data || [];
  const [received, setReceived] = useState(null);

  useEffect(() => {
    if (!received) return undefined;
    const t = setTimeout(() => navigate(`/documents/${received.document_id}`), 1500);
    return () => clearTimeout(t);
  }, [received, navigate]);

  if (loading && !data) return <Loading />;
  return (
    <>
      <ErrorMessage message={error} />
      {received ? (
        <div className="alert alert-success" role="status">
          PDF recebido. Identificador do documento: <strong>#{received.document_id}</strong>. Redirecionando para o acompanhamento...
        </div>
      ) : (
        <PdfUploadForm suppliers={suppliers} onUploaded={setReceived} />
      )}
    </>
  );
}
