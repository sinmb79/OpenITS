import "./globals.css";
import "leaflet/dist/leaflet.css";
import type { Metadata } from "next";
import type { ReactNode } from "react";

export const metadata: Metadata = {
  title: "OpenITS Dashboard",
  description: "Phase 0A dashboard scaffold for OpenITS",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
