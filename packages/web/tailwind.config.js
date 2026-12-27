/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "Consolas", "monospace"],
      },
      colors: {
        ink: "rgb(var(--jarvis-bg-rgb) / <alpha-value>)",
        paper: "rgb(var(--jarvis-text-rgb) / <alpha-value>)",
        "ink-fixed": "#101419",
        "paper-fixed": "#f5f6f8",
        "fg-secondary": "rgb(var(--jarvis-text-secondary-rgb) / <alpha-value>)",
        "fg-muted": "rgb(var(--jarvis-text-muted-rgb) / <alpha-value>)",
        "forge-gold": "#ffc400",
        "forge-gold-hover": "#ffda59",
        "forge-gold-deep": "#9a7000",
        petrol: {
          950: "#082a3a",
          900: "#0b3a50",
          800: "#0f4c68",
          700: "#006b95",
        },
        jarvis: {
          50: "#eaf8ff",
          200: "#a9e4ff",
          300: "#71d1f6",
          500: "#00a6e2",
        },
        surface: {
          DEFAULT: "rgb(var(--jarvis-surface-rgb) / <alpha-value>)",
          elevated: "rgb(var(--jarvis-surface-elevated-rgb) / <alpha-value>)",
          border: "rgb(var(--jarvis-border-rgb) / <alpha-value>)",
        },
      },
    },
  },
  plugins: [],
};
