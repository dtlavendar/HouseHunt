import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./app/**/*.{ts,tsx}",
    "./components/**/*.{ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        accent: {
          50: "#eff8f8",
          500: "#0f8e8b",
          600: "#0c7a78",
          700: "#0a5e5d",
        },
        deal: "#16a34a",
        fair: "#ca8a04",
        over: "#dc2626",
        nodata: "#9ca3af",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};

export default config;
