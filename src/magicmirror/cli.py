import argparse
from collections.abc import Sequence

from magicmirror import convert


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="magicmirror",
        description="Convert files between supported formats offline.",
    )
    parser.add_argument("source", help="Source file or directory to convert.")
    parser.add_argument("dest", help="Destination file or directory to write.")
    parser.add_argument(
        "--src-ext",
        help="Source extension override. Required for directory conversion.",
    )
    parser.add_argument(
        "--dst-ext",
        help="Destination extension override. Required for directory conversion.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        outputs = convert(
            args.source,
            args.dest,
            src_ext=args.src_ext,
            dst_ext=args.dst_ext,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    for output in outputs:
        print(output)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
