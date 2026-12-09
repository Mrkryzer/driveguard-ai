/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        dg: {
          bg: "#F5F7FA",
          card: "#FFFFFF",
          blue: "#2878E8",
          softBlue: "#EAF2FF",
          text: "#172033",
          muted: "#8490A2",
          border: "#E8EDF3",
          success: "#16A36A",
          warning: "#E9A23B",
          critical: "#E5484D",
        },
      },
      fontFamily: {
        sans: [
          "-apple-system",
          "BlinkMacSystemFont",
          '"SF Pro Display"',
          '"SF Pro Text"',
          "Inter",
          "system-ui",
          "sans-serif",
        ],
        mono: ['"SF Mono"', "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
      },
    },
  },
  plugins: [],
};
