"use client";

import { useRef, useEffect } from "react";
import type { Message } from "@/types/chat";
import { MessageBubble } from "@/components/MessageBubble";
import { TypingIndicator } from "@/components/TypingIndicator";
import { WelcomeScreen } from "@/components/WelcomeScreen";
import styles from "./ChatMessages.module.css";

interface ChatMessagesProps {
  messages: Message[];
  isLoading: boolean;
  onQuickQuestion: (question: string) => void;
}


export function ChatMessages({ messages, isLoading, onQuickQuestion }: ChatMessagesProps) {
  const bottomRef = useRef<HTMLDivElement>(null);


  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isLoading]);

  return (
    <div className={styles.container} id="chat-messages">
      {messages.length === 0 && (
        <WelcomeScreen onQuickQuestion={onQuickQuestion} />
      )}

      {messages.map((msg) => (
        <MessageBubble key={msg.id} message={msg} />
      ))}

      {isLoading && <TypingIndicator />}

      <div ref={bottomRef} />
    </div>
  );
}
