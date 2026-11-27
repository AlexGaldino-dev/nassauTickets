import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import App from './App';
import { AuthProvider } from './auth';

const SENHA = process.env.SEED_PASSWORD || 'Lab@2026!';
const abrir = (rota) => render(<MemoryRouter initialEntries={[rota]}><AuthProvider><App /></AuthProvider></MemoryRouter>);
afterEach(() => { cleanup(); sessionStorage.clear(); localStorage.clear(); });

describe('fluxo completo (front + API reais)', () => {
  it('tótem emite senha, atendente chama/inicia/encerra, painel exibe, gestor vê relatórios', async () => {
    const u = userEvent.setup();

    // 1) Cliente no tótem
    abrir('/totem');
    await u.click(await screen.findByRole('button', { name: /Atendimento geral/i }));
    const emitida = await screen.findByText(/Número completo: \d{6}-SG\d{3}/);
    const numero = /(\d{6}-SG\d{3})/.exec(emitida.textContent)[1];
    cleanup();

    // 2) Atendente: login → guichê → chamar → iniciar → encerrar
    abrir('/atendente');
    await u.type(await screen.findByLabelText(/Usuário/i), 'atendente1');
    await u.type(screen.getByLabelText(/^Senha$/i), SENHA);
    await u.click(screen.getByRole('button', { name: /^Entrar$/ }));
    await screen.findByRole('heading', { name: /Terminal do atendente/i });
    await waitFor(() => expect(screen.getByRole('option', { name: /Guichê 1/ })).toBeTruthy());
    await u.selectOptions(screen.getByLabelText(/Meu guichê/i), '1');
    const chamar = screen.getByRole('button', { name: /Chamar próximo/i });
    await waitFor(() => expect(chamar.disabled).toBe(false));
    await u.click(chamar);
    await screen.findByText(/Senha .* chamada no guichê 1/i);
    await u.click(screen.getByRole('button', { name: /Chamar novamente/i }));
    await screen.findByText(/chamada novamente \(última chamada\)/i);
    await u.click(screen.getByRole('button', { name: /Iniciar atendimento/i }));
    await screen.findByLabelText(/Tempo de atendimento/i);
    await u.click(screen.getByLabelText(/Modo demonstração/i));
    await u.click(screen.getByRole('button', { name: /Encerrar atendimento/i }));
    await screen.findByText(/atendimento encerrado/i);
    cleanup();

    // 3) Painel mostra a senha chamada (2ª chamada → "ÚLTIMA CHAMADA") e o guichê
    abrir('/painel');
    await screen.findByText('ÚLTIMA CHAMADA');
    expect(document.querySelector('.painel-guiche').textContent).toBe('1');
    cleanup();

    // 4) Gestor: relatórios refletem o atendimento (encerra a sessão do atendente antes)
    sessionStorage.clear();
    abrir('/gestor');
    await u.type(await screen.findByLabelText(/Usuário/i), 'gestor1');
    await u.type(screen.getByLabelText(/^Senha$/i), SENHA);
    await u.click(screen.getByRole('button', { name: /^Entrar$/ }));
    await screen.findByRole('heading', { name: /Quantitativo geral/i });
    const detalhe = await screen.findByRole('region', { name: /Relatório detalhado/i });
    await waitFor(() => expect(within(detalhe).getByText(numero)).toBeTruthy());
    const aud = await screen.findByRole('region', { name: /Relatório de auditoria/i });
    expect(within(aud).getAllByText(/Atendente 1/).length).toBeGreaterThan(0);
  });

  it('bloqueia o atendente em /gestor', async () => {
    const u = userEvent.setup();
    abrir('/gestor');
    await u.type(await screen.findByLabelText(/Usuário/i), 'atendente2');
    await u.type(screen.getByLabelText(/^Senha$/i), SENHA);
    await u.click(screen.getByRole('button', { name: /^Entrar$/ }));
    await screen.findByText(/não tem acesso a esta área/i);
  });
});
