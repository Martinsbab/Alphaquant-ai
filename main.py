#!/usr/bin/env python3
"""
AlphaQuant AI - Main Entry Point

Entry point for the AlphaQuant AI quantitative trading platform.
Supports running as API server, CLI, or background worker.
"""

from __future__ import annotations

import sys
import asyncio
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table
from loguru import logger

from alphaquant.config import get_settings
from alphaquant.config.logging import init_logging, get_logger

# Initialize logging early
init_logging()
log = get_logger(__name__)

# Create Typer apps
app = typer.Typer(
    name="alphaquant",
    help="AlphaQuant AI - Quantitative Trading Platform",
    add_completion=False,
    no_args_is_help=True,
    rich_markup_mode="rich",
)

api_app = typer.Typer(name="api", help="API server commands")
cli_app = typer.Typer(name="cli", help="CLI commands")
worker_app = typer.Typer(name="worker", help="Background worker commands")
data_app = typer.Typer(name="data", help="Data management commands")
strategy_app = typer.Typer(name="strategy", help="Strategy management commands")
portfolio_app = typer.Typer(name="portfolio", help="Portfolio management commands")
backtest_app = typer.Typer(name="backtest", help="Backtesting commands")
optimize_app = typer.Typer(name="optimize", help="Optimization commands")
ml_app = typer.Typer(name="ml", help="Machine learning commands")

# Add sub-apps
app.add_typer(api_app, name="api")
app.add_typer(cli_app, name="cli")
app.add_typer(worker_app, name="worker")
app.add_typer(data_app, name="data")
app.add_typer(strategy_app, name="strategy")
app.add_typer(portfolio_app, name="portfolio")
app.add_typer(backtest_app, name="backtest")
app.add_typer(optimize_app, name="optimize")
app.add_typer(ml_app, name="ml")

console = Console()


# --- Version Callback ---

def version_callback(value: bool) -> None:
    """Print version and exit."""
    if value:
        settings = get_settings()
        console.print(f"[bold cyan]AlphaQuant AI[/bold cyan] v{settings.app_version}")
        console.print(f"API Version: {settings.api_version}")
        console.print(f"Environment: {settings.env}")
        console.print(f"Python: {sys.version.split()[0]}")
        raise typer.Exit()


# --- Main Callback ---

@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        "-v",
        callback=version_callback,
        is_eager=True,
        help="Show version and exit",
    ),
    config_file: Optional[Path] = typer.Option(
        None,
        "--config",
        "-c",
        help="Path to configuration file",
        envvar="ALPHAQUANT_CONFIG",
    ),
    env_file: Optional[Path] = typer.Option(
        None,
        "--env-file",
        "-e",
        help="Path to .env file",
        envvar="ALPHAQUANT_ENV_FILE",
    ),
    debug: bool = typer.Option(
        False,
        "--debug",
        "-d",
        help="Enable debug mode",
        envvar="ALPHAQUANT_DEBUG",
    ),
) -> None:
    """
    AlphaQuant AI - Quantitative Trading Platform with AI/ML Integration

    A production-grade platform for quantitative research, strategy development,
    portfolio optimization, and automated trading.
    """
    if debug:
        import logging
        logging.getLogger().setLevel(logging.DEBUG)
        log.info("Debug mode enabled")


# --- API Commands ---

@api_app.command("serve")
def api_serve(
    host: str = typer.Option("0.0.0.0", "--host", "-h", help="Host to bind"),
    port: int = typer.Option(8000, "--port", "-p", help="Port to bind"),
    workers: int = typer.Option(1, "--workers", "-w", help="Number of workers"),
    reload: bool = typer.Option(False, "--reload", "-r", help="Enable auto-reload"),
    log_level: str = typer.Option("info", "--log-level", help="Log level"),
) -> None:
    """Start the API server."""
    log.info("Starting API server", host=host, port=port, workers=workers, reload=reload)

    import uvicorn

    uvicorn.run(
        "alphaquant.presentation.api.main:app",
        host=host,
        port=port,
        workers=workers if not reload else 1,
        reload=reload,
        log_level=log_level.lower(),
        factory=False,
    )


@api_app.command("health")
def api_health(
    host: str = typer.Option("localhost", "--host", help="API host"),
    port: int = typer.Option(8000, "--port", help="API port"),
) -> None:
    """Check API health."""
    import httpx

    url = f"http://{host}:{port}/health"
    try:
        response = httpx.get(url, timeout=5.0)
        if response.status_code == 200:
            console.print("[green]✓[/green] API is healthy")
            console.print_json(response.text)
        else:
            console.print(f"[red]✗[/red] API returned status {response.status_code}")
            console.print_json(response.text)
    except Exception as e:
        console.print(f"[red]✗[/red] Failed to connect to API: {e}")
        raise typer.Exit(1)


# --- CLI Info Commands ---

@cli_app.command("info")
def cli_info() -> None:
    """Show system information."""
    settings = get_settings()

    table = Table(title="AlphaQuant AI System Information")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Application", settings.app_name)
    table.add_row("Version", settings.app_version)
    table.add_row("API Version", settings.api_version)
    table.add_row("Environment", settings.env)
    table.add_row("Debug Mode", str(settings.debug))
    table.add_row("Timezone", settings.timezone)
    table.add_row("Trading Timezone", settings.trading_timezone)

    # Database (hide password)
    db_url = settings.database.url
    if "@" in db_url:
        db_url = db_url.split("@")[-1]
    table.add_row("Database", db_url)
    table.add_row("Redis", settings.redis.url)
    table.add_row("Kafka", settings.kafka.bootstrap_servers)

    console.print(table)

    # Feature flags
    feature_table = Table(title="Feature Flags")
    feature_table.add_column("Feature", style="cyan")
    feature_table.add_column("Enabled", style="green")

    for attr in dir(settings.features):
        if not attr.startswith("_"):
            value = getattr(settings.features, attr)
            if isinstance(value, bool):
                status = "[green]✓[/green]" if value else "[red]✗[/red]"
                feature_table.add_row(attr.replace("_", " ").title(), status)

    console.print(feature_table)


@cli_app.command("config")
def cli_config(
    show_secrets: bool = typer.Option(False, "--show-secrets", help="Show secret values"),
) -> None:
    """Show current configuration."""
    settings = get_settings()

    def print_settings(obj: object, prefix: str = "", depth: int = 0) -> None:
        indent = "  " * depth
        for attr in dir(obj):
            if attr.startswith("_"):
                continue
            value = getattr(obj, attr)
            if callable(value):
                continue
            if hasattr(value, "__dict__") and not isinstance(value, (str, Path)):
                print_settings(value, f"{prefix}{attr}.", depth + 1)
            else:
                display_value = value
                if hasattr(value, "get_secret_value") and not show_secrets:
                    display_value = "***"
                elif isinstance(value, Path):
                    display_value = str(value)
                console.print(f"{indent}{prefix}{attr} = {display_value}")

    print_settings(settings)


# --- Worker Commands ---

@worker_app.command("start")
def worker_start(
    concurrency: int = typer.Option(4, "--concurrency", "-c", help="Worker concurrency"),
    queues: str = typer.Option("default", "--queues", "-q", help="Comma-separated queue names"),
    log_level: str = typer.Option("info", "--log-level", help="Log level"),
) -> None:
    """Start Celery worker."""
    log.info("Starting worker", concurrency=concurrency, queues=queues)

    try:
        from alphaquant.infrastructure.messaging.celery_app import celery_app
    except ImportError:
        console.print("[red]✗[/red] Celery app not available. Install with: pip install 'alphaquant-ai[worker]'")
        raise typer.Exit(1)

    argv = [
        "worker",
        f"--concurrency={concurrency}",
        f"--queues={queues}",
        f"--loglevel={log_level}",
        "--pool=prefork",
    ]
    celery_app.worker_main(argv)


@worker_app.command("beat")
def worker_beat(
    log_level: str = typer.Option("info", "--log-level", help="Log level"),
) -> None:
    """Start Celery beat scheduler."""
    log.info("Starting beat scheduler")

    try:
        from alphaquant.infrastructure.messaging.celery_app import celery_app
    except ImportError:
        console.print("[red]✗[/red] Celery app not available. Install with: pip install 'alphaquant-ai[worker]'")
        raise typer.Exit(1)

    argv = [
        "beat",
        f"--loglevel={log_level}",
        "--scheduler=celery.beat.PersistentScheduler",
    ]
    celery_app.worker_main(argv)


@worker_app.command("flower")
def worker_flower(
    port: int = typer.Option(5555, "--port", "-p", help="Flower port"),
    basic_auth: Optional[str] = typer.Option(None, "--auth", help="Basic auth user:pass"),
) -> None:
    """Start Flower monitoring."""
    log.info("Starting Flower", port=port)

    try:
        from alphaquant.infrastructure.messaging.celery_app import celery_app
    except ImportError:
        console.print("[red]✗[/red] Celery app not available. Install with: pip install 'alphaquant-ai[worker]'")
        raise typer.Exit(1)

    argv = [
        "flower",
        f"--port={port}",
        "--persist=true",
    ]
    if basic_auth:
        argv.append(f"--basic-auth={basic_auth}")
    celery_app.worker_main(argv)


# --- Data Commands ---

@data_app.command("download")
def data_download(
    symbols: str = typer.Option(..., "--symbols", "-s", help="Comma-separated symbols"),
    start: str = typer.Option(..., "--start", help="Start date (YYYY-MM-DD)"),
    end: Optional[str] = typer.Option(None, "--end", help="End date (YYYY-MM-DD)"),
    provider: str = typer.Option("yfinance", "--provider", "-p", help="Data provider"),
    interval: str = typer.Option("1d", "--interval", "-i", help="Data interval"),
    output: Optional[Path] = typer.Option(None, "--output", "-o", help="Output file"),
) -> None:
    """Download market data."""
    from alphaquant.application.services.data_service import DataService

    symbol_list = [s.strip().upper() for s in symbols.split(",")]

    log.info("Downloading market data", symbols=symbol_list, start=start, end=end, provider=provider)

    async def _download():
        service = DataService()
        data = await service.download_market_data(
            symbols=symbol_list,
            start_date=start,
            end_date=end,
            provider=provider,
            interval=interval,
        )

        if output:
            data.to_parquet(output)
            log.info("Data saved", path=str(output))
        else:
            console.print(data.head(20).to_string())

    asyncio.run(_download())


@data_app.command("list-symbols")
def data_list_symbols(
    exchange: Optional[str] = typer.Option(None, "--exchange", "-e", help="Exchange filter"),
    provider: str = typer.Option("yfinance", "--provider", "-p", help="Data provider"),
) -> None:
    """List available symbols."""
    from alphaquant.application.services.data_service import DataService

    async def _list():
        service = DataService()
        symbols = await service.get_available_symbols(exchange=exchange, provider=provider)

        table = Table(title=f"Available Symbols ({provider})")
        table.add_column("Symbol", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Exchange", style="yellow")
        table.add_column("Type", style="blue")

        for sym in symbols[:100]:  # Limit display
            table.add_row(sym.symbol, sym.name, sym.exchange, sym.asset_class)

        console.print(table)
        console.print(f"Total: {len(symbols)} symbols")

    asyncio.run(_list())


# --- Strategy Commands ---

@strategy_app.command("list")
def strategy_list(
    category: Optional[str] = typer.Option(None, "--category", "-c", help="Strategy category"),
) -> None:
    """List available strategies."""
    from alphaquant.application.services.strategy_service import StrategyService

    async def _list():
        service = StrategyService()
        strategies = await service.list_strategies(category=category)

        table = Table(title="Available Strategies")
        table.add_column("ID", style="cyan")
        table.add_column("Name", style="green")
        table.add_column("Category", style="yellow")
        table.add_column("Description", style="blue")
        table.add_column("Parameters", style="magenta")

        for strat in strategies:
            table.add_row(
                str(strat.id),
                strat.name,
                strat.category,
                strat.description[:50] + "..." if len(strat.description) > 50 else strat.description,
                ", ".join(strat.parameters.keys()) if strat.parameters else "None",
            )

        console.print(table)

    asyncio.run(_list())


# --- Placeholder Commands (to be implemented) ---

def _not_implemented(command: str) -> None:
    """Placeholder for not yet implemented commands."""
    console.print(f"[yellow]![/yellow] Command '{command}' not yet implemented")
    console.print("This will be implemented in the next development phase.")


@portfolio_app.command("optimize")
def portfolio_optimize() -> None:
    """Optimize portfolio."""
    _not_implemented("portfolio optimize")


@backtest_app.command("run")
def backtest_run() -> None:
    """Run backtest."""
    _not_implemented("backtest run")


@optimize_app.command("strategy")
def optimize_strategy() -> None:
    """Optimize strategy parameters."""
    _not_implemented("optimize strategy")


@ml_app.command("train")
def ml_train() -> None:
    """Train ML model."""
    _not_implemented("ml train")


# --- Entry Point ---

if __name__ == "__main__":
    app()