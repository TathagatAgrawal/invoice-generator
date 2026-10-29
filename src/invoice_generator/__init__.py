"""Invoice Generator: create polished invoice PDFs from a web editor."""


def main() -> None:
    """Entry point for the ``invoice-generator`` command."""
    from invoice_generator.cli import main as cli_main

    cli_main()
