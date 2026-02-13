"""Resume parser entry point for CLI mode or API mode."""

import argparse
import sys
from collections.abc import Sequence

from resume_parser.entrypoints import api, cli


def main(argv: Sequence[str] | None = None) -> int:
    """Run API mode with `--api`; otherwise forward args to CLI mode."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--api", action="store_true")
    parser.add_argument("--help", action="store_true")
    args, remaining = parser.parse_known_args(list(argv) if argv is not None else None)

    if args.api:
        api.main()
        return 0

    cli_args = ["--help"] if args.help and not remaining else remaining
    return cli.main(cli_args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
