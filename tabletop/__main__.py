import argparse
import json
from pathlib import Path

from tabletop.data import summarize_dataset
from tabletop.metrics import aggregate


def main():
    parser = argparse.ArgumentParser(description="Franka tabletop offline data and evaluation utilities")
    parser.add_argument("command", choices=["validate", "metrics"])
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = (summarize_dataset if args.command == "validate" else aggregate)(args.input)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(2, f"validation failed: {exc}\n")
    output = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()
