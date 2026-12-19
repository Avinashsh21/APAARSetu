/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: { navy: "#123B65", brand: "#1976D2", teal: "#13A89E", surface: "#F5F7FB" },
      fontFamily: { sans: ["Source Sans 3", "Segoe UI", "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
};
