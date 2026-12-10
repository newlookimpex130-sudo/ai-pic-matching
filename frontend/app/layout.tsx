import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI Photo Finder — Find Every Moment. Find Every Face.",
  description:
    "Connect your Google Drive, select a photo album, upload a reference selfie and let AI discover every photograph containing that person.",
  icons: { icon: "/favicon.svg" },
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="font-sans">{children}</body>
    </html>
  );
}
