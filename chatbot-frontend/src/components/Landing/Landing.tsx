import styles from "./Landing.module.css";

export function Landing() {
  return (
    <div className={styles.landing}>
      <div className={styles.content}>
        <div className={styles.badge}>
          <span className={styles.badgeDot} />
          Sistema RAG activo
        </div>

        <h1 className={styles.title}>
          Plan Estatal de Desarrollo
          <br />
          <span className={styles.titleAccent}>Hidalgo 2022–2028</span>
        </h1>

        <p className={styles.description}>
          Consulta el documento oficial mediante inteligencia artificial.
          Pregunta sobre ejes estratégicos, indicadores, programas sociales,
          infraestructura, y más — todo fundamentado directamente en el plan.
        </p>

        <div className={styles.stats}>
          <div className={styles.statItem}>
            <div className={styles.statValue}>204</div>
            <div className={styles.statLabel}>Páginas</div>
          </div>
          <div className={styles.statItem}>
            <div className={styles.statValue}>1,411</div>
            <div className={styles.statLabel}>Chunks</div>
          </div>
          <div className={styles.statItem}>
            <div className={styles.statValue}>9</div>
            <div className={styles.statLabel}>Ejes</div>
          </div>
        </div>

        <p className={styles.cta}>
          Haz clic en el botón de chat en la esquina inferior derecha para
          comenzar ↘
        </p>
      </div>
    </div>
  );
}
