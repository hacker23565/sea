"""sea-cli health — Vérifie tous les services SEA"""
import click,httpx
@click.command()
@click.option("--gateway",default="http://localhost:8080")
def health(gateway):
    """Vérifie la santé de tous les services SEA"""
    try:
        import httpx
        r=httpx.get(f"{gateway}/health",timeout=5)
        click.echo(f"✅ Gateway: {r.json().get('status')}")
        for svc,status in r.json().get("services",{}).items():
            icon="✅" if status=="ok" else "⚠️" if status=="degraded" else "❌"
            click.echo(f"  {icon} {svc}: {status}")
    except Exception as e:click.echo(f"❌ Erreur: {e}")
