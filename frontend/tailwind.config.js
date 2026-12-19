/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        kforce: {
          purple: '#3B2384',
          'purple-dark': '#28165F',
          'purple-deep': '#1D0E47',
          'purple-light': '#F3F0FC',
          orange: '#F57C00',
          'orange-hover': '#E65100',
          'orange-light': '#FFF7ED',
        },
        navy: {
          950: '#1D0E47',
          900: '#28165F',
          800: '#3B2384',
          700: '#4A2E9B',
        },
        brand: {
          50: '#F3F0FC',
          100: '#E6E0F8',
          500: '#3B2384',
          600: '#321D73',
          700: '#28165F',
          800: '#1D0E47',
        }
      }
    },
  },
  plugins: [],
}
