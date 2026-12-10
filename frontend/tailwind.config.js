/** @type {import('tailwindcss').Config} */
export default {
  darkMode: ["class"],
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    container: {
      center: true,
      padding: {
        DEFAULT: "1.25rem",
        lg: "2rem",
      },
      screens: {
        "2xl": "1200px",
      },
    },
    extend: {
      colors: {
        // EverPages palette: warm ivory, parchment, beige, dusty rose, deep brown
        ivory: {
          DEFAULT: "#FBF7F0",
          50: "#FEFCF8",
          100: "#FBF7F0",
          200: "#F6EFE3",
        },
        parchment: {
          DEFAULT: "#F3EAD8",
          100: "#F8F2E7",
          200: "#F3EAD8",
          300: "#EADFC9",
        },
        beige: {
          DEFAULT: "#DCCDB4",
          light: "#E9DFCC",
          dark: "#C4B196",
        },
        rose: {
          DEFAULT: "#C08C86",
          light: "#D8AFA9",
          dark: "#A5716C",
        },
        brown: {
          DEFAULT: "#3E2F27",
          muted: "#6B5748",
          soft: "#8C7767",
          ink: "#2A1F19",
        },
        border: "hsl(var(--border))",
        input: "hsl(var(--input))",
        ring: "hsl(var(--ring))",
        background: "hsl(var(--background))",
        foreground: "hsl(var(--foreground))",
        primary: {
          DEFAULT: "hsl(var(--primary))",
          foreground: "hsl(var(--primary-foreground))",
        },
        secondary: {
          DEFAULT: "hsl(var(--secondary))",
          foreground: "hsl(var(--secondary-foreground))",
        },
        muted: {
          DEFAULT: "hsl(var(--muted))",
          foreground: "hsl(var(--muted-foreground))",
        },
        accent: {
          DEFAULT: "hsl(var(--accent))",
          foreground: "hsl(var(--accent-foreground))",
        },
        destructive: {
          DEFAULT: "hsl(var(--destructive))",
          foreground: "hsl(var(--destructive-foreground))",
        },
        card: {
          DEFAULT: "hsl(var(--card))",
          foreground: "hsl(var(--card-foreground))",
        },
        popover: {
          DEFAULT: "hsl(var(--popover))",
          foreground: "hsl(var(--popover-foreground))",
        },
      },
      fontFamily: {
        serif: ["Fraunces", "Cormorant Garamond", "Georgia", "serif"],
        sans: ["Karla", "Inter", "system-ui", "sans-serif"],
      },
      borderRadius: {
        lg: "var(--radius)",
        md: "calc(var(--radius) - 2px)",
        sm: "calc(var(--radius) - 4px)",
      },
      boxShadow: {
        paper: "0 1px 2px rgba(62,47,39,0.05), 0 8px 24px -12px rgba(62,47,39,0.18)",
        "paper-lg": "0 2px 4px rgba(62,47,39,0.06), 0 18px 40px -18px rgba(62,47,39,0.25)",
        ink: "inset 0 1px 0 rgba(255,255,255,0.55)",
      },
      backgroundImage: {
        "paper-grain":
          "radial-gradient(circle at 20% 20%, rgba(192,140,134,0.06), transparent 55%), radial-gradient(circle at 80% 0%, rgba(220,205,180,0.25), transparent 45%)",
      },
      keyframes: {
        "fade-up": {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        "ink-in": {
          "0%": { opacity: "0", filter: "blur(4px)" },
          "100%": { opacity: "1", filter: "blur(0)" },
        },
      },
      animation: {
        "fade-up": "fade-up 0.6s ease-out both",
        "ink-in": "ink-in 0.8s ease-out both",
      },
    },
  },
  plugins: [],
}
