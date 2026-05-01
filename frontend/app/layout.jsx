import "./globals.css";

export const metadata = {
  title: "AI Streamer Control",
  description: "Autonomous AI Twitch streamer dashboard and overlay"
};

export default function RootLayout({ children }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
