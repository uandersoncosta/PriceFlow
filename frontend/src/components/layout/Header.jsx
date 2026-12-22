import styles from './Header.module.css';

export default function Header({ title }) {
  return (
    <header className={styles.header}>
      <h1 className="h4 mb-0">{title}</h1>
      <span className="text-secondary small">Gestão inteligente de tabelas de preços</span>
    </header>
  );
}
