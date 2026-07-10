import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "#0B0F14",
        surface: "#111823",
        "surface-alt": "#1A2330",
        border: "#25303F",
        primary: {
          DEFAULT: "#2563EB",
          hover: "#1D4ED8",
        },
        danger: "#DC2626",
        warning: "#D97706",
        success: "#16A34A",
        muted: "#8592A6",
      },
      fontFamily: {
        sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "monospace"],
      },
    },
  },
  plugins: [],
} satisfies Config;
