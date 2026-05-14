import styles from "./WelcomeScreen.module.css";

const QUICK_QUESTIONS = [
  "¿Cuáles son los 9 ejes del plan estatal?",
  "¿Qué programas sociales contempla el plan?",
  "¿Cuál es la visión prospectiva 2040?",
  "¿Qué dice el plan sobre seguridad?",
];

interface WelcomeScreenProps {
  onQuickQuestion: (question: string) => void;
}


export function WelcomeScreen({ onQuickQuestion }: WelcomeScreenProps) {
  return (
    <div className={styles.welcome}>
      <div className={styles.icon}>🏛️</div>
      <h4 className={styles.title}>¡Bienvenido!</h4>
      <p className={styles.text}>
        Soy tu asistente para consultar el Plan Estatal de Desarrollo
        de Hidalgo. Pregúntame lo que necesites.
      </p>
      <div className={styles.questions}>
        {QUICK_QUESTIONS.map((q, i) => (
          <button
            key={i}
            className={styles.questionBtn}
            onClick={() => onQuickQuestion(q)}
          >
            {q}
          </button>
        ))}
      </div>
    </div>
  );
}
