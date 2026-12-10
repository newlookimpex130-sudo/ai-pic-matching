import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        navy: {
          50: "#f4f7fb",
          100: "#e6edf6",
          200: "#c9d8ea",
          300: "#9db9d6",
          400: "#6a92bd",
          500: "#4574a5",
          600: "#345b88",
          700: "#2b496e",
          800: "#1b2f4a",
          900: "#101f34",
          950: "#081324",
        },
        accent: {
          400: "#5ad1c3",
          500: "#22b8a7",
          600: "#129686",
        },
      },
      fontFamily: {
        sans: ["var(--font-sans)", "ui-sans-serif", "system-ui", "sans-serif"],
      },
      boxShadow: {
        soft: "0 20px 60px -20px rgba(16, 31, 52, 0.25)",
        glow: "0 0 0 1px rgba(34,184,167,0.25), 0 24px 60px -24px rgba(34,184,167,0.35)",
      },
      keyframes: {
        float: {
          "0%, 100%": { transform: "translateY(0px)" },
          "50%": { transform: "translateY(-10px)" },
        },
        scan: {
          "0%": { transform: "translateY(-100%)", opacity: "0" },
          "50%": { opacity: "1" },
          "100%": { transform: "translateY(400%)", opacity: "0" },
        },
        fadeUp: {
          "0%": { opacity: "0", transform: "translateY(16px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
      },
      animation: {
        float: "float 6s ease-in-out infinite",
        scan: "scan 3s ease-in-out infinite",
        "fade-up": "fadeUp 0.6s ease-out both",
      },
    },
  },
  plugins: [],
};

export default config;
