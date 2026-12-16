import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "RKS AI Automation OS — Command Center",
  description: "RKS Global AI Consulting Pvt. Ltd. — 100-Agent, 10-Human Autonomous Company Operating System",
  icons: {
    icon: "/favicon.png",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">{children}</body>
    </html>
  );
}
