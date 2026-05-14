/**
 * Tipos compartidos para el sistema de chat.
 */

export interface Source {
  pagina: number;
  tema: string;
  extracto: string;
}

export interface Message {
  id: string;
  role: "user" | "bot";
  content: string;
  sources?: Source[];
  time: string;
}

export interface ChatAPIResponse {
  response: string;
  sources: Source[];
  model: string;
  time_seconds: number;
}
