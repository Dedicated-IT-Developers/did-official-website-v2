/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./static/**/*.js",
    "./**/forms.py",
  ],
  darkMode: 'class',
  theme: {
      extend: {
          colors: {
              accent: '#e74c3c',
              primary: {
                  DEFAULT: 'var(--color-primary)',
                  hover: 'var(--color-primary-hover)'
              },
              background: {
                  DEFAULT: 'var(--color-background)',
                  secondary: 'var(--color-background-secondary)'
              },
              text: {
                  DEFAULT: 'var(--color-text)',
                  secondary: 'var(--color-text-secondary)'
              },
              border: 'var(--color-border)'
          }
      }
  },
  plugins: [],
}

