import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ARTEX-X | Security Intelligence",
  description: "Local-first AI-assisted cybersecurity assessment platform",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
