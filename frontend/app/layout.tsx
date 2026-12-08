import type { Metadata } from "next";
import { Archivo, Fraunces } from "next/font/google";
import Sidebar from "@/components/Sidebar";
import "./globals.css";

const archivo = Archivo({ subsets: ["latin"], variable: "--font-archivo" });
const fraunces = Fraunces({ subsets: ["latin"], variable: "--font-fraunces" });

export const metadata: Metadata = {
  title: "AgriAI — Agricultural Decision Support",
  description:
    "Crop recommendation, disease detection, yield prediction and market price prediction in one interface.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${archivo.variable} ${fraunces.variable}`}>
      <body>
        <div className="shell">
          <Sidebar />
          <main className="main">{children}</main>
        </div>
      </body>
    </html>
  );
}
