import ModuleNav from "./ModuleNav";
import type { Metadata } from "next";
import "./globals.css";
import TelemetryCapture from "./telemetry-capture";

export const metadata: Metadata = {
  title: "Brasaland · Operaciones",
  description: "Panel de operaciones de Brasaland",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="es">
      <body><TelemetryCapture /><ModuleNav />{children}</body>
    </html>
  );
}
