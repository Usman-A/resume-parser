"""CLI entrypoint for resume parsing."""

import argparse
import json
from collections.abc import Sequence

from resume_parser.entrypoints.bootstrap import build_framework
from resume_parser.utils.logging import get_logger, setup_logging


def _build_parser() -> argparse.ArgumentParser:
    """Create CLI parser with command help and extraction summary."""
    parser = argparse.ArgumentParser(
        prog="resume-parser",
        description=(
            "Resume parser CLI. Uses spaCy for name extraction, regex for email extraction, "
            "and an LLM for skills extraction."
        ),
    )
    subcommands = parser.add_subparsers(dest="command", required=True)

    parse_cmd = subcommands.add_parser(
        "parse",
        help="Parse one resume file (supports .doc, .docx, .pdf).",
        description="Parse one resume file. Supported formats: .doc, .docx, .pdf.",
    )
    parse_cmd.add_argument("file_path", help="Path to resume file (.doc, .docx, .pdf)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run CLI commands and return process exit code."""
    setup_logging()
    logger = get_logger(__name__)
    args = _build_parser().parse_args(list(argv) if argv is not None else None)
    logger.debug(f"CLI parsed command args: command={args.command}")

    if args.command == "parse":
        logger.debug(f"CLI parse target path: {args.file_path}")
        framework = build_framework()
        result = framework.parse_resume(args.file_path)
        print(json.dumps(result.to_dict(), ensure_ascii=True))
        logger.info(f"Parsed resume via CLI: {args.file_path}")
        return 0

    logger.error("Unsupported CLI call/command")
    return 2
