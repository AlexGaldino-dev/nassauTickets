"""Comandos: flask seed · flask simular · flask fechar-expediente"""
from datetime import date

import click

from . import domain as d
from .clock import clock
from .extensions import db
from .models import Guiche, User
from .security import hash_senha


def register_cli(app):
    @app.cli.command("seed")
    def seed():
        """Cria usuários de TESTE (1 gestor, 5 atendentes) e 5 guichês. Idempotente."""
        senha = app.config["SEED_PASSWORD"]
        base = [("gestor1", "Gestor de Teste", d.GESTOR)] + \
               [(f"atendente{i}", f"Atendente {i}", d.ATENDENTE) for i in range(1, 6)]
        for login, nome, perfil in base:
            if not User.query.filter_by(login=login).first():
                db.session.add(User(login=login, nome=nome, perfil=perfil, senha_hash=hash_senha(senha)))
        for n in range(1, 6):
            if not db.session.get(Guiche, n):
                db.session.add(Guiche(numero=n, ativo=True))
        db.session.commit()
        click.echo("Seed concluído: gestor1, atendente1..5 e guichês 1..5.")

    @app.cli.command("simular")
    @click.option("--data", "dia", required=True, help="AAAA-MM-DD (data sem senhas)")
    @click.option("--total", default=80, show_default=True)
    @click.option("--guiches", default=3, show_default=True)
    @click.option("--seed", "semente", default=None, type=int)
    def simular(dia, total, guiches, semente):
        from .services.simulation_service import simular_dia
        click.echo(simular_dia(date.fromisoformat(dia), total, guiches, semente))

    @app.cli.command("fechar-expediente")
    def fechar():
        """Descarta senhas restantes (use em cron às 17:00; também é feito de forma preguiçosa)."""
        from .services.ticket_service import descartar_restantes
        click.echo(f"{descartar_restantes()} senha(s) descartada(s) em {clock.now()}.")
