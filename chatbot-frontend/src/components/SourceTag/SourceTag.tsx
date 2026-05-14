import type { Source } from "@/types/chat";
import styles from "./SourceTag.module.css";

interface SourceTagProps {
  source: Source;
}


export function SourceTag({ source }: SourceTagProps) {
  return (
    <span className={styles.tag} title={source.extracto}>
      📄 Pág. {source.pagina}
      {source.tema ? ` — ${source.tema.slice(0, 40)}` : ""}
    </span>
  );
}
