import argparse
from collections.abc import Sequence
import subprocess
import sys

from magicmirror import convert
from magicmirror.enhancement import enhance, install_ai_backend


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
    parser.add_argument("--width", type=int, help="Resize image output to this width.")
    parser.add_argument("--height", type=int, help="Resize image output to this height.")
    parser.add_argument("--scale", type=float, help="Scale image output by this factor.")
    parser.add_argument(
        "--quality",
        type=int,
        help="Image quality for JPG/JPEG and WEBP output, from 1 to 100.",
    )
    return parser


def build_enhance_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="magicmirror enhance",
        description="Enhance an image with a local AI backend.",
    )
    parser.add_argument("source", help="Source image to enhance.")
    parser.add_argument("dest", help="Destination image to write.")
    parser.add_argument(
        "--backend",
        default="realesrgan-ncnn-vulkan",
        help="AI backend to use: realesrgan-ncnn-vulkan, waifu2x-ncnn-vulkan, or swinir.",
    )
    parser.add_argument("--ai-scale", type=int, help="AI upscale ratio for supported backends.")
    parser.add_argument("--ai-model", help="AI model name for supported backends.")
    parser.add_argument("--tile", type=int, help="Tile size for supported backends. Use 0 for backend default.")
    return parser


def build_install_ai_backend_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="magicmirror install-ai-backend",
        description="Install a local AI enhancement backend.",
    )
    parser.add_argument("backend", help="AI backend to install.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    raw_args = list(sys.argv[1:] if argv is None else argv)
    if raw_args[:1] == ["enhance"]:
        parser = build_enhance_parser()
        args = parser.parse_args(raw_args[1:])
        try:
            output = enhance(
                args.source,
                args.dest,
                backend=args.backend,
                ai_scale=args.ai_scale,
                ai_model=args.ai_model,
                tile=args.tile,
            )
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(output)
        return 0

    if raw_args[:1] == ["install-ai-backend"]:
        parser = build_install_ai_backend_parser()
        args = parser.parse_args(raw_args[1:])
        try:
            output = install_ai_backend(args.backend)
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            parser.error(str(exc))
        print(output)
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
