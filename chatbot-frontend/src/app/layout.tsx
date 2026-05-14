import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Plan Estatal de Desarrollo — Chatbot Institucional",
  description:
    "Consulta el Plan Estatal de Desarrollo 2022-2028 del Estado de Hidalgo mediante inteligencia artificial. Pregunta sobre ejes estratégicos, indicadores, programas y más.",
  keywords:
    "Hidalgo, Plan Estatal, Desarrollo, Chatbot, IA, Gobierno, 2022, 2028",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="es" suppressHydrationWarning>
      <body suppressHydrationWarning>{children}</body>
    </html>
  );
}
