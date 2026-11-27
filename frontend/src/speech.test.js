import { describe, expect, it } from 'vitest';
import { digitosPorExtenso, textoChamada } from './speech';
import { paraCsv } from './csv';
import { cronometro, duracao, paraData, senhaCurta } from './format';

describe('áudio da chamada', () => {
  it('informa prioridade, sequencial e guichê', () => {
    expect(textoChamada({ tipo: 'SP', sequencia: 12, guiche: 3, chamada: 1 }))
      .toBe('Senha prioritária, S P zero um dois. Guichê 3.');
  });
  it('precede com "Última chamada" na 2ª chamada', () => {
    expect(textoChamada({ tipo: 'SG', sequencia: 1, guiche: 2, chamada: 2 })).toMatch(/^Última chamada\. Senha geral/);
  });
  it('lê o sequencial dígito a dígito', () => expect(digitosPorExtenso(105)).toBe('um zero cinco'));
});

describe('formatação', () => {
  it('abrevia a numeração da senha', () => expect(senhaCurta('261123-SP001')).toBe('SP 001'));
  it('interpreta o horário de Recife (UTC-3)', () => expect(paraData('2026-11-23T10:00:00').toISOString()).toBe('2026-11-23T13:00:00.000Z'));
  it('formata durações', () => { expect(duracao(75)).toBe('1 min 15 s'); expect(duracao(null)).toBe('—'); expect(cronometro(65000)).toBe('01:05'); });
});

describe('CSV', () => {
  it('escapa separador/aspas e neutraliza fórmulas', () => {
    const csv = paraCsv([{ a: 'x;y', b: '=SOMA(1)' }], [{ titulo: 'A', valor: (l) => l.a }, { titulo: 'B', valor: (l) => l.b }]);
    expect(csv).toBe('A;B\r\n"x;y";\'=SOMA(1)');
  });
});
