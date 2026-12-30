import "leaflet/dist/leaflet.css";
import "./globals.css";
import Nav from "@/components/Nav";
import type { Metadata, Viewport } from "next";

export const metadata: Metadata = { title: "RoadSense" };
export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#1d2025" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <Nav />
        <main className="mx-auto max-w-6xl px-4 py-8">{children}</main>
      </body>
    </html>
  );
}
