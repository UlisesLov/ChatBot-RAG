"use client";

import { useState, useCallback } from "react";
import { useChat } from "@/hooks/useChat";
import { ChatToggleButton } from "@/components/ChatToggleButton";
import { ChatPanel } from "@/components/ChatPanel";


export function ChatWidget() {
  const [isOpen, setIsOpen] = useState(false);
  const [isClosing, setIsClosing] = useState(false);
  const { messages, isLoading, sendMessage } = useChat();

  const toggleChat = useCallback(() => {
    if (isOpen) {
      setIsClosing(true);
      setTimeout(() => {
        setIsOpen(false);
        setIsClosing(false);
      }, 250);
    } else {
      setIsOpen(true);
    }
  }, [isOpen]);

  return (
    <>
      <ChatToggleButton isOpen={isOpen} onClick={toggleChat} />
      {isOpen && (
        <ChatPanel
          messages={messages}
          isLoading={isLoading}
          isClosing={isClosing}
          onSendMessage={sendMessage}
        />
      )}
    </>
  );
}
