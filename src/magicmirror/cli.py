import argparse
from collections.abc import Sequence
import sys

from magicmirror import convert
from magicmirror.deps import install_deps


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="magicmirror",
        description="Convert files between supported formats offline.",
        epilog="commands:\n  install-deps    Download optional local helper tools.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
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
    parser.add_argument("--width", type=int, help="Resize image output to this width.")
    parser.add_argument("--height", type=int, help="Resize image output to this height.")
    parser.add_argument("--scale", type=float, help="Scale image output by this factor.")
    parser.add_argument(
        "--quality",
        type=int,
        help="Image quality for JPG/JPEG and WEBP output, from 1 to 100.",
    )
    return parser


def build_install_deps_parser() -> argparse.ArgumentParser:
    return argparse.ArgumentParser(
        prog="magicmirror install-deps",
        description="Download optional local helper tools used by magicmirror.",
    )


def main(argv: Sequence[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    if raw_args[:1] == ["install-deps"]:
        build_install_deps_parser().parse_args(raw_args[1:])
        print(install_deps())
        return 0

    parser = build_parser()
    args = parser.parse_args(raw_args)

    try:
        outputs = convert(
            args.source,
            args.dest,
            src_ext=args.src_ext,
            dst_ext=args.dst_ext,
            width=args.width,
            height=args.height,
            scale=args.scale,
            quality=args.quality,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    for output in outputs:
        print(output)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
