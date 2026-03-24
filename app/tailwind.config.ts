import type { Config } from 'tailwindcss'

export default {
  content: [
    './index.html',
    './main.tsx',
    './routeTree.gen.ts',
    './components/**/*.{ts,tsx}',
    './lib/**/*.{ts,tsx}',
    './routes/**/*.{ts,tsx}',
    './styles/**/*.{ts,tsx,css}',
  ],
  theme: {
    extend: {
      colors: {
        base: '#06111f',
        panel: '#091a2d',
        glow: '#36f3c8',
        ember: '#ff8d3a',
        azure: '#53a7ff',
      },
      boxShadow: {
        glass: '0 20px 80px rgba(0, 0, 0, 0.4)',
        neon: '0 0 40px rgba(54, 243, 200, 0.25)',
      },
      backgroundImage: {
        grid: 'radial-gradient(circle at 1px 1px, rgba(255,255,255,0.08) 1px, transparent 0)',
      },
      fontFamily: {
        display: ['"Space Grotesk"', 'ui-sans-serif', 'system-ui'],
        body: ['"Manrope"', 'ui-sans-serif', 'system-ui'],
      },
    },
  },
  plugins: [],
} satisfies Config
