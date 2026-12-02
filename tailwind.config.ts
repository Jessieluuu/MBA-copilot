import type { Config } from 'tailwindcss';

const config: Config = {
  content: [
    './app/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        // Columbia Blue (the light brand blue sits at 200) and a deep navy for contrast.
        columbia: {
          50: '#f3f9fd',
          100: '#e4f1f9',
          200: '#b9d9eb',
          300: '#92c3e0',
          400: '#6aaad3',
          500: '#4a90c2',
          600: '#2f74a8',
          700: '#255b86',
          800: '#1d4668',
          900: '#16344e',
        },
        navy: {
          50: '#f1f5fb',
          100: '#dfe8f5',
          200: '#bfd0ea',
          600: '#173f7a',
          700: '#10305f',
          800: '#0b2448',
          900: '#071a35',
        },
      },
    },
  },
  plugins: [],
};

export default config;
