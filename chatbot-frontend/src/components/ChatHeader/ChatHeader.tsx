import styles from "./ChatHeader.module.css";


export function ChatHeader() {
  return (
    <div className={styles.header}>
      <div className={styles.avatar}>🏛️</div>
      <div>
        <h3 className={styles.title}>Plan Estatal de Desarrollo</h3>
        <p className={styles.subtitle}>
          <span className={styles.onlineDot} />
          Hidalgo 2022–2028 · IA activa
        </p>
      </div>
    </div>
  );
}
