from thinkflow.database import get_session
import typer
from rich.console import Console
from .storage.repository import add_thought
from .storage.models import Thought
console=Console()
app=typer.Typer()


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())
@app.command()
def hello(name: str="Givani"):
    console.print(f"Hello {name}!", style="bold green")

@app.command()
def capture(content:str):
    """
    Capture a thought as text
    """
    thought=Thought(content=content,source="text")
    # console.print(f"this is a thought: {content}")
    with next(get_session()) as session:
        saved_thought=add_thought(session,thought)
    console.print(f"Thought captured: {saved_thought.content}")
    
if __name__ == "__main__":
    app()