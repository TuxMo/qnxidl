"""
Command-line interface for qnxidl.

Main commands:
- validate: Validate YAML specification
- generate: Generate C code from specification
- build: Compile generated code
- verify: Run verification suite
"""

import sys
import shutil
from pathlib import Path
from typing import Optional
import typer
from qnxidl.application.services import SpecificationService
from qnxidl.application.build_service import BuildService
from qnxidl.infrastructure.file_generator import FileGenerator

app = typer.Typer(help="QNX Resource Manager Code Generator")


@app.command()
def validate(spec_path: Path = typer.Argument(..., help="Path to resmgr.yaml")) -> None:
    """Validate a resource manager specification."""
    try:
        service = SpecificationService()
        rm = service.load_specification(spec_path)
        typer.echo(f"✓ Specification '{rm.name.value}' is valid")
        typer.echo(f"  Mount path: {rm.mount_path}")
        typer.echo(f"  Concurrency: {rm.concurrency}")
        typer.echo(f"  Commands: {len(rm.devctls)}")
    except Exception as e:
        typer.echo(f"✗ Validation failed: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def generate(
    spec_path: Path = typer.Argument(..., help="Path to resmgr.yaml"),
    output: Path = typer.Option(".", "-o", "--output", help="Output directory"),
) -> None:
    """Generate C code from specification."""
    try:
        service = SpecificationService()
        rm = service.load_specification(spec_path)
        
        output_dir = Path(output)
        gen = FileGenerator(rm, output_dir)
        files = gen.generate_all()
        copied_spec = output_dir / "resmgr.yaml"
        if spec_path.resolve() != copied_spec.resolve():
            shutil.copyfile(spec_path, copied_spec)
        files["specification"] = copied_spec
        
        typer.echo(f"✓ Code generation complete for '{rm.name.value}'")
        typer.echo(f"  Output directory: {output_dir.absolute()}")
        typer.echo(f"  Generated files:")
        for file_type, file_path in sorted(files.items()):
            typer.echo(f"    - {file_path.name}")
        
    except Exception as e:
        typer.echo(f"✗ Generation failed: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def build(
    output_dir: Path = typer.Argument(".", help="Directory with generated files"),
    verbose: bool = typer.Option(False, "-v", "--verbose", help="Print compiler output"),
) -> None:
    """Build generated code."""
    try:
        output_path = Path(output_dir)
        spec_file = output_path / "resmgr.yaml"
        
        if not spec_file.exists():
            gen_files = list(output_path.glob("gen_*.h"))
            if not gen_files:
                raise FileNotFoundError(
                    f"No spec found in {output_path}"
                )
            typer.echo("✗ Unable to build without spec", err=True)
            raise typer.Exit(1)
        
        service = SpecificationService()
        rm = service.load_specification(spec_file)
        
        build_service = BuildService(rm, output_path)
        success = build_service.build(verbose=verbose)
        
        if success:
            typer.echo(f"✓ Build succeeded for '{rm.name.value}'")
        else:
            typer.echo("✗ Build failed", err=True)
            raise typer.Exit(1)
            
    except Exception as e:
        typer.echo(f"✗ Build error: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def verify(
    output_dir: Path = typer.Argument(".", help="Directory with compiled binaries"),
    local: bool = typer.Option(False, "--local", help="Run locally"),
    host: Optional[str] = typer.Option(None, "--host", help="SSH target host"),
    port: int = typer.Option(22, "--port", help="SSH port"),
) -> None:
    """Run verification suite."""
    try:
        output_path = Path(output_dir)
        
        if local:
            typer.echo("✓ Running verification suite locally")
            typer.echo("  (Local verification not yet implemented)")
        elif host:
            typer.echo(f"✓ Running verification suite on {host}:{port}")
            typer.echo("  (SSH verification not yet implemented)")
        else:
            typer.echo("✗ Must specify --local or --host", err=True)
            raise typer.Exit(1)
            
    except Exception as e:
        typer.echo(f"✗ Verification error: {e}", err=True)
        raise typer.Exit(1)


def main() -> None:
    """Main entry point."""
    app()
