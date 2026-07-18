from pathlib import Path
from PIL import Image


class ImageFormats:
    PNG = '.png'
    JPG = ['.jpg', '.jpeg']
    GIF = '.gif' 
    WEB = '.webp'


def convert_single(source: str | Path, out_format: str, dest: str | Path | None = None):
    # Open WebP image and convert to PNG
    source = Path(source)
    dest_path = Path(dest) if dest is not None else source.with_suffix(out_format)
    with Image.open(source) as image:
        image.convert("RGB").save(dest_path)


def convert_dir(source: str | Path, out_format: str, dest: str | Path | None = None):
    source_path = Path(source)
    dest_path = Path(dest) if dest is not None else source_path
    dest_path.mkdir(parents=True, exist_ok=True)

    for image_path in source_path.iterdir():
        if image_path.is_file() and image_path.suffix != out_format:
            output_path = dest_path / f"{image_path.stem}{out_format}"

            with Image.open(image_path) as img:
                img.convert("RGB").save(output_path)
            print(f"Converted: {image_path}")


def convert(source: str | Path, out_format: str, dest: str | Path | None = None):
    path = Path(source)
    if path.is_dir():
        convert_dir(source, out_format, dest)
    elif path.is_file():
        convert_single(source, out_format, dest)
    else:
        raise FileNotFoundError(source)

if __name__ == '__main__':
    src = r"C:\Users\me\icons\fnmt.webp"
    convert(src, ImageFormats.PNG)
