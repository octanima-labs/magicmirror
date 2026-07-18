# magicmirror

magicmirror is a fully offline file conversion toolkit.

The first milestone focuses on image conversion and serialization conversion.
Archive conversion is planned after the package and current converters are
stable.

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

magicmirror currently supports PNG, JPG/JPEG, WEBP, JSON, YAML/YML, TOML, and
XML conversion for files and directories.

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

Convert serialization formats:

```sh
magicmirror data.json data.yaml
mm config.toml config.json
magicmirror data.xml data.json
```

Serialization output is written in a pretty, deterministic format where the
target format supports it.

The Python API exposes the same behavior:

```python
from magicmirror import convert

convert("source.webp", "dest.png")
convert("source_dir", "dest_dir", src_ext="webp", dst_ext="png")
```

## Documentation

Public documentation is not available yet.

## License

MIT
