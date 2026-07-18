# magicmirror

magicmirror is a fully offline file conversion toolkit.

The first milestone focuses on image conversion. Archive and serialization
conversion are planned after the package and image behavior are stable.

magicmirror is inspired by [ConvertAPI](https://www.convertapi.com/), but it is
not affiliated with ConvertAPI and does not depend on any online conversion
service.

## Installation

Packaging is still being normalized. Install instructions will be added once the
public interface is stable.

## Usage

The current implementation lives in `src/magicmirror/images.py` and supports
PNG, JPG/JPEG, and WEBP conversion for files and directories.

A stable CLI has not been added yet. The current Python API is still pre-release:

```python
from magicmirror.images import convert

convert("source.webp", "dest.png")
convert("source_dir", "dest_dir", src_ext="webp", dst_ext="png")
```

## Documentation

Public documentation is not available yet.

## License

MIT
