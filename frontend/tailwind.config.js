/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#172026",
        line: "#d6dde3",
        panel: "#f7f9fb",
        accent: "#197278",
        warn: "#b95000"
      }
    }
  },
  plugins: []
};
