# magicmirror

magicmirror is a fully offline file conversion toolkit.

The first milestone focuses on image, serialization, and archive conversion.

magicmirror is inspired by [ConvertAPI](https://www.convertapi.com/), but it is
not affiliated with ConvertAPI and does not depend on any online conversion
service.

## Installation

Install from the repository root or a built distribution:

```sh
pip install .
```

For local development, run commands through Hatch:

```sh
hatch run magicmirror --help
hatch run mm --help
```

## Usage

magicmirror currently supports PNG, JPG/JPEG, WEBP, JSON, YAML/YML, TOML, XML,
ZIP, TAR, TAR.GZ, TGZ, and read-only RAR conversion for files and directories.

Convert a file:

```sh
magicmirror source.webp dest.png
# or
mm source.webp dest.png
```

Convert matching files in a directory:

```sh
magicmirror source_dir dest_dir --src-ext webp --dst-ext png
# or
mm source_dir dest_dir --src-ext webp --dst-ext png
```

Directory conversion requires `--src-ext` and `--dst-ext`. File conversion can
infer extensions from file names, and explicit extension flags take precedence.

Resize or tune image output:

```sh
magicmirror source.webp dest.jpg --width 800 --quality 85
mm source.png dest.webp --scale 0.5 --quality 80
```

Image resize preserves aspect ratio when only `--width` or `--height` is
provided. Passing both dimensions forces an exact output size. `--scale` cannot
be combined with `--width` or `--height`. `--quality` is only valid for JPG/JPEG
and WEBP output.

Convert serialization formats:

```sh
magicmirror data.json data.yaml
mm config.toml config.json
magicmirror data.xml data.json
```

Serialization output is written in a pretty, deterministic format where the
target format supports it.

Convert archives:

```sh
magicmirror archive.tar archive.zip
mm archive.tgz archive.zip
magicmirror archive.rar archive.zip
magicmirror source_dir archive.tar.gz
```

Archive conversion is backed by `patool`. Some archive formats, especially RAR
input, may require system archive tools available on `PATH`. RAR output is not
supported.

Enhance an image with a local AI backend:

```sh
magicmirror enhance input.jpg output.png
mm enhance input.jpg output.png --ai-scale 4
magicmirror enhance input.jpg output.png --ai-model realesrgan-x4plus --tile 400
```

The first enhancement backend is `realesrgan-ncnn-vulkan`. magicmirror looks for
the backend executable under `src/magicmirror/tools/ai/realesrgan-ncnn-vulkan/`
inside the installed package or source tree. The future installer command exists
but does not install anything yet:

```sh
magicmirror install-ai-backend realesrgan-ncnn-vulkan
```

The Python API exposes the same behavior:

```python
from magicmirror import convert

convert("source.webp", "dest.png")
convert("source_dir", "dest_dir", src_ext="webp", dst_ext="png")
convert("source.webp", "dest.jpg", width=800, quality=85)
```

## Documentation

Public documentation is not available yet.

## License

MIT
