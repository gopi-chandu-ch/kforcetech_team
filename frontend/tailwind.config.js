/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        base: '#070b14',
        panel: '#0e1624',
        panel2: '#121c2f',
        accent: '#4f8cff',
        accent2: '#7c5cff',
        glow: '#5eead4'
      },
      boxShadow: {
        glass: '0 8px 32px rgba(0,0,0,.35), inset 0 1px 0 rgba(255,255,255,.04)'
      },
      backgroundImage: {
        'radial-grid': 'radial-gradient(circle at 20% 10%, rgba(79,140,255,.18), transparent 35%), radial-gradient(circle at 80% 0%, rgba(124,92,255,.16), transparent 30%)'
      }
    }
  },
  plugins: []
}
