import type { Metadata, Viewport } from "next";
import { Manrope, Noto_Nastaliq_Urdu } from "next/font/google";
import "./globals.css";

const manrope = Manrope({ subsets: ["latin"], variable: "--font-manrope" });
const nastaliq = Noto_Nastaliq_Urdu({
  subsets: ["arabic"],
  weight: ["400", "700"],
  variable: "--font-nastaliq",
});

export const metadata: Metadata = {
   title: "Rabta | Nature's Fresh Organic Store",
  description:
    "Ask Nature's Fresh about products, prices, delivery and orders in English, Urdu or Roman Urdu.",};

export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
  viewportFit: "cover",
  themeColor: "#0f5257",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className={`${manrope.variable} ${nastaliq.variable} font-sans antialiased`}>
        {children}
      </body>
    </html>
  );
}
