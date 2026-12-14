/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        navy: {
          900: 'var(--bg-main)',
          800: 'var(--bg-input)',
          700: 'var(--bg-card)',
          600: 'var(--border-color)',
        },
        cyber: {
          cyan: 'var(--color-cyan-primary)',
          heading: 'var(--color-cyan-heading)',
        },
        txt: {
          primary: 'var(--text-primary)',
          secondary: 'var(--text-secondary)',
        },
        err: {
          bg: 'var(--error-bg)',
          border: 'var(--error-border)',
          text: 'var(--error-text)',
        },
      },
      fontFamily: {
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
    },
  },
  plugins: [],
}
