import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';

// Integração REAL: monta as telas React (jsdom) e chama a API Flask via proxy do Vite.
// Pré-requisitos: API em :5000 (flask seed + IGNORAR_EXPEDIENTE=true se fora do horário) e `npm run dev` em :5173.
export default defineConfig({
  plugins: [react()],
  test: {
    environment: 'jsdom',
    environmentOptions: { jsdom: { url: process.env.FRONT_URL || 'http://localhost:5173' } },
    include: ['src/**/*.integracao.test.jsx'],
    setupFiles: ['./src/setup.integracao.js'],
    testTimeout: 30000,
  },
});
