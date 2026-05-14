"use client";

import type { Message } from "@/types/chat";
import { ChatHeader } from "@/components/ChatHeader";
import { ChatMessages } from "@/components/ChatMessages";
import { ChatInput } from "@/components/ChatInput";
import styles from "./ChatPanel.module.css";

interface ChatPanelProps {
  messages: Message[];
  isLoading: boolean;
  isClosing: boolean;
  onSendMessage: (message: string) => void;
}


export function ChatPanel({ messages, isLoading, isClosing, onSendMessage }: ChatPanelProps) {
  return (
    <div
      className={`${styles.panel} ${isClosing ? styles.closing : ""}`}
      role="dialog"
      aria-label="Chatbot del Plan Estatal de Desarrollo"
    >
      <ChatHeader />
      <ChatMessages
        messages={messages}
        isLoading={isLoading}
        onQuickQuestion={onSendMessage}
      />
      <ChatInput onSend={onSendMessage} disabled={isLoading} />
    </div>
  );
}
