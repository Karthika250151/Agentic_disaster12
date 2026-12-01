/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#0B1220', panel: '#111C2E', card: '#17243A', line: '#26354B',
        accent: '#4F8CFF', cyan: '#35C6D8', ink: '#F8FAFC', mute: '#94A3B8',
        risk: { critical: '#EF4444', high: '#F97316', moderate: '#EAB308', low: '#22C55E' },
      },
      fontFamily: { sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Noto Sans Tamil', 'sans-serif'] },
    },
  },
  plugins: [],
}
