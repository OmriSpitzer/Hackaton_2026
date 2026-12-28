/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        hamal: {
          bg: "#0a101d",
          panel: "#111c30",
          panelsoft: "#16233a",
          border: "#24324a",
          text: "#e6edf7",
          muted: "#8ea1c0",
          low: "#2fae60",
          mid: "#f5c518",
          high: "#f08c2e",
          danger: "#b12a4b",
        },
      },
      fontFamily: {
        hebrew: [
          '"Segoe UI"',
          '"Arial Hebrew"',
          "Arial",
          "Tahoma",
          "sans-serif",
        ],
      },
    },
  },
  plugins: [],
};
