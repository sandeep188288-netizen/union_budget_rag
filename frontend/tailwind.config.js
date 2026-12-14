/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        paper: "#FDFBF7",
        surface: "#F6F2EA",
        accent: "#9E472A",
        "accent-hover": "#853A21",
        ink: "#1A1918",
        muted: "#6B655E",
        border: "#E4DDD5",
      },
      fontFamily: {
        serif: ['"Newsreader"', "Georgia", "Cambria", "serif"],
        sans: ['"Inter"', "system-ui", "-apple-system", "sans-serif"],
        mono: ['"JetBrains Mono"', "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
