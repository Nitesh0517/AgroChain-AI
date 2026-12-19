/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx,ts,tsx}'],
  theme: {
    extend: {
      colors: {
        forest: {
          950: '#071F18',
          900: '#0A2A21',
          800: '#0E3B2E',
          700: '#145240',
          600: '#1B6B53',
        },
        emeraldBrand: {
          500: '#10B981',
          600: '#059669',
          400: '#34D399',
        },
        cream: {
          50: '#FAFBFA',
          100: '#F4F6F1',
          200: '#EFEBE1',
          300: '#E4DCC9',
        },
        gold: {
          400: '#E5B95C',
          500: '#C89B3C',
          600: '#A67C28',
        },
      },
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'monospace'],
      },
      boxShadow: {
        soft: '0 4px 20px -2px rgba(10, 42, 33, 0.06), 0 1px 4px rgba(10, 42, 33, 0.04)',
        card: '0 1px 2px rgba(10, 42, 33, 0.04), 0 8px 24px -6px rgba(10, 42, 33, 0.06)',
        glow: '0 10px 30px -10px rgba(16, 185, 129, 0.35)',
      },
    },
  },
  plugins: [],
}
