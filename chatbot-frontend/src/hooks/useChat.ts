"use client";

import { useState, useCallback } from "react";
import type { Message, ChatAPIResponse } from "@/types/chat";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getTime(): string {
  return new Date().toLocaleTimeString("es-MX", {
    hour: "2-digit",
    minute: "2-digit",
  });
}


export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);

  const sendMessage = useCallback(
    async (text: string) => {
      const msg = text.trim();
      if (!msg || isLoading) return;

      const userMessage: Message = {
        id: crypto.randomUUID(),
        role: "user",
        content: msg,
        time: getTime(),
      };

      setMessages((prev) => [...prev, userMessage]);
      setIsLoading(true);

      try {
        const historyForAPI = messages.slice(-6).map((m) => ({
          role: m.role === "bot" ? "assistant" : "user",
          content: m.content,
        }));

        const res = await fetch(`${API_URL}/chat`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            message: msg,
            history: historyForAPI,
          }),
        });

        if (!res.ok) throw new Error(`HTTP ${res.status}`);

        const data: ChatAPIResponse = await res.json();

        const botMessage: Message = {
          id: crypto.randomUUID(),
          role: "bot",
          content: data.response,
          sources: data.sources,
          time: getTime(),
        };

        setMessages((prev) => [...prev, botMessage]);
      } catch {
        const errorMessage: Message = {
          id: crypto.randomUUID(),
          role: "bot",
          content:
            "Lo siento, no pude conectarme con el servidor. Asegúrate de que el backend esté ejecutándose en " +
            API_URL,
          time: getTime(),
        };
        setMessages((prev) => [...prev, errorMessage]);
      } finally {
        setIsLoading(false);
      }
    },
    [isLoading, messages]
  );

  return { messages, isLoading, sendMessage };
}
