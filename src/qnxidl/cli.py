"""
CLI interface for qnxidl using typer.
"""

import typer
from pathlib import Path
import yaml

from qnxidl.schema import ResmgrSpec
from qnxidl.validator import validate_spec
from qnxidl.ir import build_ir
from qnxidl.file_generator import FileGenerator

app = typer.Typer(help="QNX 8.0 Resource Manager Interface Compiler")


@app.command()
def validate(spec_file: Path = typer.Argument(..., help="Path to resmgr.yaml")) -> None:
    """Validate a resmgr.yaml specification."""
    if not spec_file.exists():
        typer.echo(f"Error: {spec_file} not found", err=True)
        raise typer.Exit(1)

    try:
        with open(spec_file) as f:
            spec_dict = yaml.safe_load(f)

        # Parse and validate
        spec = ResmgrSpec(**spec_dict)
        validate_spec(spec)

        typer.echo(f"✓ {spec_file}: Valid resource manager specification")
        typer.echo(f"  Name: {spec.name}")
        typer.echo(f"  Mount: {spec.mount_path}")
        typer.echo(f"  Concurrency: {spec.runtime.concurrency}")
        typer.echo(f"  Custom types: {len(spec.types)}")
        typer.echo(f"  devctl commands: {len(spec.devctls)}")
        typer.echo(f"  Pulses: {len(spec.pulses)}")

    except yaml.YAMLError as e:
        typer.echo(f"Error: YAML parse error in {spec_file}:", err=True)
        typer.echo(f"  {e}", err=True)
        raise typer.Exit(1)
    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def generate(
    spec_file: Path = typer.Argument(..., help="Path to resmgr.yaml"),
    output_dir: Path = typer.Option(".", "-o", "--output", help="Output directory"),
) -> None:
    """Generate resource manager scaffolding from a specification."""
    try:
        with open(spec_file) as f:
            spec_dict = yaml.safe_load(f)

        spec = ResmgrSpec(**spec_dict)
        validate_spec(spec)

        ir = build_ir(spec)
        gen = FileGenerator(output_dir, ir)
        files = gen.generate_all()

        typer.echo(f"✓ Generated {len(files)} files in {output_dir}")
        for name, path in files.items():
            typer.echo(f"  - {path.name}")

    except Exception as e:
        typer.echo(f"Error: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def build(cwd: Path = typer.Option(".", help="Working directory")) -> None:
    """Build the resource manager with qcc."""
    typer.echo(f"Building in {cwd}")
    typer.echo("(implementation coming +)")


@app.command()
def verify(cwd: Path = typer.Option(".", help="Working directory")) -> None:
    """Build and verify on QNX 8.0 QEMU target."""
    typer.echo(f"Verifying in {cwd}")
    typer.echo("(implementation coming +)")


def main() -> None:
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()
