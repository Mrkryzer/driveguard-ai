/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        dg: {
          bg: "#07111F",
          card: "#0D1B2A",
          elevated: "#122438",
          border: "#1C324B",
          blue: "#2498F5",
          cyan: "#56C8FF",
          text: "#FFFFFF",
          muted: "#94A9BD",
          amber: "#F59E0B",
          red: "#EF4444",
          green: "#22C55E",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
      animation: {
        "scan-line": "scanline 2.8s ease-in-out infinite",
      },
      keyframes: {
        scanline: {
          "0%, 100%": { transform: "translateY(0%)", opacity: "0.2" },
          "50%": { transform: "translateY(100%)", opacity: "0.75" },
        },
      },
    },
  },
  plugins: [],
};
