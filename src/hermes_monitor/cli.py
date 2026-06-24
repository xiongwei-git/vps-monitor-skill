from __future__ import annotations

import argparse
import logging

from .channels import StdoutHermesChannel
from .config import load_config
from .scheduler import run_once, run_scheduler


def main() -> None:
    parser = argparse.ArgumentParser(description="Run minimal Hermes monitoring checks.")
    parser.add_argument("-c", "--config", default="config.yaml", help="Path to YAML config.")
    parser.add_argument("--once", action="store_true", help="Run one scheduler iteration and exit.")
    parser.add_argument("--log-level", default="INFO", help="Python logging level.")
    args = parser.parse_args()

    logging.basicConfig(level=getattr(logging, args.log_level.upper(), logging.INFO))
    config = load_config(args.config)
    channel = StdoutHermesChannel()

    if args.once:
        run_once(config, channel)
    else:
        run_scheduler(config, channel)


if __name__ == "__main__":
    main()
