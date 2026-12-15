import animate from "tailwindcss-animate";

/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        // Deep emerald (trust, growth) + saffron (warmth, Maharashtra festivals)
        brand: {
          50: "#ecfdf4", 100: "#d2f8e3", 200: "#a8efca", 300: "#6fdea9", 400: "#36c483",
          500: "#14a868", 600: "#0a8853", 700: "#086c45", 800: "#0a5539", 900: "#0a4630", 950: "#03271a",
        },
        marigold: {
          50: "#fff8ec", 100: "#ffefd2", 200: "#ffdba4", 300: "#ffc06b", 400: "#ff9c32",
          500: "#ff800b", 600: "#f06401", 700: "#c74a04", 800: "#9e3a0c", 900: "#7f320d",
        },
        ink: { DEFAULT: "#0f1f18", soft: "#3b4a43", mute: "#6b7a73" },
        paper: "#f7f5ef",
        cream: "#fffdf8",
      },
      fontFamily: {
        sans: ['"Noto Sans Devanagari"', "system-ui", "sans-serif"],
        display: ['"Baloo 2"', '"Noto Sans Devanagari"', "system-ui", "sans-serif"],
      },
      minHeight: { touch: "48px" },
      minWidth: { touch: "48px" },
      borderRadius: { "4xl": "2rem" },
      boxShadow: {
        card: "inset 0 1px 0 rgb(255 255 255 / 0.9), 0 1px 2px rgb(15 31 24 / 0.05), 0 4px 10px -4px rgb(15 31 24 / 0.06), 0 18px 36px -22px rgb(15 31 24 / 0.25)",
        lift: "0 2px 4px rgb(15 31 24 / 0.04), 0 24px 48px -20px rgb(8 108 69 / 0.38)",
        glow: "0 10px 30px -10px rgb(255 128 11 / 0.55)",
        "glow-brand": "0 10px 30px -10px rgb(10 136 83 / 0.55)",
        inset: "inset 0 1px 0 rgb(255 255 255 / 0.25)",
      },
      backgroundImage: {
        "brand-grad": "linear-gradient(135deg, #0a8853 0%, #086c45 45%, #03271a 100%)",
        "saffron-grad": "linear-gradient(135deg, #ffc06b 0%, #ff800b 55%, #f06401 100%)",
        "hero-fade": "linear-gradient(90deg, rgb(3 39 26 / 0.92) 0%, rgb(3 39 26 / 0.75) 45%, rgb(3 39 26 / 0.15) 100%)",
        "hero-fade-m": "linear-gradient(180deg, rgb(3 39 26 / 0.35) 0%, rgb(3 39 26 / 0.92) 70%)",
      },
      keyframes: {
        "fade-up": { from: { opacity: "0", transform: "translateY(12px)" }, to: { opacity: "1", transform: "none" } },
        float: { "0%,100%": { transform: "translateY(0)" }, "50%": { transform: "translateY(-8px)" } },
        blob: { "0%,100%": { transform: "translate(0,0) scale(1)" }, "50%": { transform: "translate(20px,-15px) scale(1.08)" } },
        shimmer: { from: { backgroundPosition: "200% 0" }, to: { backgroundPosition: "-200% 0" } },
        "ken-burns": { from: { transform: "scale(1.02)" }, to: { transform: "scale(1.1)" } },
      },
      animation: {
        "fade-up": "fade-up .5s cubic-bezier(.2,.7,.2,1) both",
        float: "float 5s ease-in-out infinite",
        blob: "blob 12s ease-in-out infinite",
        shimmer: "shimmer 2.2s linear infinite",
        "ken-burns": "ken-burns 18s ease-out both",
      },
    },
  },
  plugins: [animate],
};
