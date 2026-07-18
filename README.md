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
magicmirror enhance input.jpg output.png --backend waifu2x-ncnn-vulkan --ai-model anime --ai-scale 2
magicmirror enhance input.jpg output.png --backend swinir --tile 400
magicmirror enhance input.jpg output.png --backend swinir --ai-model real_sr_x2 --ai-scale 2
```

Install a backend before first use:

```sh
magicmirror install-ai-backend realesrgan-ncnn-vulkan
magicmirror install-ai-backend waifu2x-ncnn-vulkan
magicmirror install-ai-backend swinir
```

Backend installation downloads pinned upstream assets into
`src/magicmirror/tools/ai/<backend>/` inside the installed package or source
tree. SwinIR uses its own backend-local virtual environment under
`src/magicmirror/tools/ai/swinir/venv` and installs only its default real-world
x4 model for now. After installation, enhancement runs offline.

`--ai-model` is supported for Real-ESRGAN and SwinIR. Real-ESRGAN validates
known bundled ncnn models and asks you to reinstall the backend if the model
files are missing. Supported Real-ESRGAN model names are `realesrgan-x4plus`,
`realesrnet-x4plus`, `realesrgan-x4plus-anime`, and `realesr-animevideov3`.

SwinIR supports real-world super-resolution models `real_sr_x2`, `real_sr_x4`,
and `real_sr_x4_large`. Missing SwinIR model weights are downloaded on demand
from pinned upstream URLs into `src/magicmirror/tools/ai/swinir/models/`.
`--ai-scale`, when provided, must match the selected SwinIR model scale.

`waifu2x-ncnn-vulkan` supports bundled model aliases `cunet`, `anime`, and
`photo`. Missing waifu2x model directories require rerunning
`magicmirror install-ai-backend waifu2x-ncnn-vulkan`.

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
