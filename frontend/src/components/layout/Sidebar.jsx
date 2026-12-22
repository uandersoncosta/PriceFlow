import { NavLink } from 'react-router-dom';
import styles from './Sidebar.module.css';

const LINKS = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/products', label: 'Produtos e preços' },
  { to: '/upload', label: 'Enviar PDF' },
  { to: '/documents', label: 'Documentos' },
  { to: '/suppliers', label: 'Fornecedores' },
];

export default function Sidebar() {
  return (
    <nav className={styles.sidebar} aria-label="Navegação principal">
      <div className={styles.brand}>PriceFlow</div>
      <ul className="nav flex-column">
        {LINKS.map((l) => (
          <li className="nav-item" key={l.to}>
            <NavLink
              to={l.to}
              end={l.end}
              className={({ isActive }) => `nav-link ${styles.link} ${isActive ? styles.active : ''}`}
            >
              {l.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}
