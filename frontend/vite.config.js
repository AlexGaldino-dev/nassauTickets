import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Em desenvolvimento o Vite encaminha /api e /saude para o back end Flask (sem CORS).
const alvo = process.env.VITE_PROXY_TARGET || 'http://127.0.0.1:5000';
const proxy = { '/api': alvo, '/saude': alvo };

export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy },
  preview: { port: 4173, proxy },
  // Testes de integração exigem a API no ar: rodam à parte (npm run test:integracao)
  test: { exclude: ['node_modules', '**/*.integracao.test.jsx'] },
});
