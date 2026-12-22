import { Outlet, useLocation } from 'react-router-dom';
import Sidebar from './Sidebar';
import Header from './Header';
import styles from './AppLayout.module.css';

const TITLES = {
  '/': 'Dashboard',
  '/products': 'Produtos e preços',
  '/upload': 'Enviar tabela de preços',
  '/documents': 'Documentos',
  '/suppliers': 'Fornecedores',
};

export default function AppLayout() {
  const { pathname } = useLocation();
  const key = pathname.startsWith('/documents') ? '/documents' : pathname;
  return (
    <div className={styles.shell}>
      <Sidebar />
      <div className={styles.content}>
        <Header title={TITLES[key] || 'PriceFlow'} />
        <main className={styles.main}>
          <Outlet />
        </main>
      </div>
    </div>
  );
}
