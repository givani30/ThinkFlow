import typer
from rich.console import Console

console=Console()
app=typer.Typer()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())
@app.command()
def hello(name: str="Givani"):
    console.print(f"Hello {name}!", style="bold green")
    
    
if __name__ == "__main__":
    app()