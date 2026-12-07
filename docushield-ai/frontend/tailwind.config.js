/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#ecf7f2', 100: '#d2ede1', 200: '#a6dbc4', 300: '#6fc2a0',
          400: '#3fa47d', 500: '#2a8a65', 600: '#1f6e51', 700: '#1b5842',
          800: '#173f31', 900: '#122d24', 950: '#0c1f19',
        },
        risk: { low: '#3f9e78', medium: '#d99a32', high: '#cc5a52' },
      },
      fontFamily: { sans: ['Inter', 'system-ui', 'Segoe UI', 'Roboto', 'sans-serif'] },
    },
  },
  plugins: [],
}
