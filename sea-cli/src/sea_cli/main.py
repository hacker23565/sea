"""Smart Energy Africa CLI — Outil administrateur plateforme"""
import click, httpx, json
from rich.console import Console
from rich.table import Table

console = Console()

@click.group()
@click.option('--api-url', default='https://api.sea-platform.africa', envvar='SEA_API_URL')
@click.pass_context
def cli(ctx, api_url):
    """Smart Energy Africa — CLI Administrateur"""
    ctx.ensure_object(dict)
    ctx.obj['api_url'] = api_url

@cli.command()
def status():
    """Affiche l'état de tous les services"""
    services = ["analytics-ai","telemetry","device","rule-engine","alert","connector-hub","smartmarket"]
    table = Table(title="Smart Energy Africa — État des Services")
    table.add_column("Service"); table.add_column("Statut"); table.add_column("Latence")
    for svc in services:
        try:
            r = httpx.get(f"http://sea-{svc}:8080/health", timeout=3)
            status = "✅ UP" if r.status_code == 200 else "⚠️ DEGRADED"
            latency = f"{r.elapsed.total_seconds()*1000:.0f}ms"
        except: status, latency = "❌ DOWN", "N/A"
        table.add_row(svc, status, latency)
    console.print(table)

@cli.command()
@click.argument('site_id')
@click.option('--module', default='all', help='Module IoT (solar, grid, wind...)')
def report(site_id, module):
    """Génère un rapport IA pour un site"""
    console.print(f"[blue]Génération rapport IA — Site: {site_id}, Module: {module}[/blue]")
    # Appel sea-analytics-ai
    r = httpx.post(f"http://sea-analytics-ai:8000/api/v1/reports/generate",
                   json={"site_id": site_id, "module": module, "period_days": 30})
    console.print(r.json())

if __name__ == "__main__":
    cli()
