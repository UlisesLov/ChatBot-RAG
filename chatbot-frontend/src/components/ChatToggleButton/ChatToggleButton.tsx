"use client";

import { ChatIcon, CloseIcon } from "@/components/icons";
import styles from "./ChatToggleButton.module.css";

interface ChatToggleButtonProps {
  isOpen: boolean;
  onClick: () => void;
}


export function ChatToggleButton({ isOpen, onClick }: ChatToggleButtonProps) {
  return (
    <button
      className={`${styles.button} ${isOpen ? styles.open : ""}`}
      onClick={onClick}
      aria-label={isOpen ? "Cerrar chat" : "Abrir chat"}
      id="chat-toggle-btn"
    >
      {isOpen ? <CloseIcon /> : <ChatIcon />}
    </button>
  );
}
