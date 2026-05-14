import type { Message } from "@/types/chat";
import { SourceTag } from "@/components/SourceTag";
import styles from "./MessageBubble.module.css";

interface MessageBubbleProps {
  message: Message;
}


export function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div className={`${styles.message} ${isUser ? styles.user : styles.bot}`}>
      <div className={`${styles.bubble} ${isUser ? styles.bubbleUser : styles.bubbleBot}`}>
        {message.content}

        {message.sources && message.sources.length > 0 && (
          <div className={styles.sources}>
            {message.sources.map((src, i) => (
              <SourceTag key={i} source={src} />
            ))}
          </div>
        )}
      </div>
      <div className={`${styles.time} ${isUser ? styles.timeUser : ""}`}>
        {message.time}
      </div>
    </div>
  );
}
