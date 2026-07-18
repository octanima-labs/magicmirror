import json
import tomllib
from pathlib import Path

import xmltodict
import yaml

from magicmirror import convert
from magicmirror.cli import main


DATA = {
    "name": "magicmirror",
    "count": 2,
    "enabled": True,
    "items": ["json", "yaml", "toml"],
    "nested": {"key": "value"},
}
FIXTURES = Path(__file__).parent / "fixtures"


def write_json(path: Path, data: object = DATA) -> None:
    path.write_text(json.dumps(data), encoding="utf-8")


def write_yaml(path: Path, data: object = DATA) -> None:
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding="utf-8")


def write_toml(path: Path) -> None:
    path.write_text(
        '\n'.join(
            [
                'name = "magicmirror"',
                'count = 2',
                'enabled = true',
                'items = ["json", "yaml", "toml"]',
                '',
                '[nested]',
                'key = "value"',
                '',
            ]
        ),
        encoding="utf-8",
    )


def test_convert_json_to_yaml_pretty_output(tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    dest = tmp_path / "dest.yaml"
    write_json(source)

    assert convert(source, dest) == [dest]

    assert yaml.safe_load(dest.read_text(encoding="utf-8")) == DATA
    assert dest.read_text(encoding="utf-8").startswith("name: magicmirror\n")


def test_convert_yaml_to_json_pretty_output(tmp_path: Path) -> None:
    source = tmp_path / "source.yaml"
    dest = tmp_path / "dest.json"
    write_yaml(source)

    assert convert(source, dest) == [dest]

    assert json.loads(dest.read_text(encoding="utf-8")) == DATA
    assert '\n  "name": "magicmirror"' in dest.read_text(encoding="utf-8")


def test_convert_toml_to_json(tmp_path: Path) -> None:
    source = tmp_path / "source.toml"
    dest = tmp_path / "dest.json"
    write_toml(source)

    assert convert(source, dest) == [dest]

    assert json.loads(dest.read_text(encoding="utf-8")) == DATA


def test_convert_json_to_toml(tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    dest = tmp_path / "dest.toml"
    write_json(source)

    assert convert(source, dest) == [dest]

    assert tomllib.loads(dest.read_text(encoding="utf-8")) == DATA


def test_convert_xml_to_json(tmp_path: Path) -> None:
    source = FIXTURES / "data.xml"
    dest = tmp_path / "dest.json"

    assert convert(source, dest) == [dest]
    assert json.loads(dest.read_text(encoding="utf-8")) == {
        "project": {
            "name": "magicmirror",
            "count": "2",
            "enabled": "true",
            "items": ["json", "yaml", "toml", "xml"],
            "nested": {"key": "value"},
        }
    }


def test_convert_json_to_xml(tmp_path: Path) -> None:
    source = FIXTURES / "data.json"
    dest = tmp_path / "dest.xml"

    assert convert(source, dest) == [dest]
    assert xmltodict.parse(dest.read_text(encoding="utf-8"))["project"]["name"] == "magicmirror"
    assert "\n\t<name>magicmirror</name>" in dest.read_text(encoding="utf-8")


def test_convert_yaml_to_xml(tmp_path: Path) -> None:
    source = FIXTURES / "data.yaml"
    dest = tmp_path / "dest.xml"

    assert convert(source, dest) == [dest]
    assert xmltodict.parse(dest.read_text(encoding="utf-8"))["project"]["nested"] == {"key": "value"}


def test_convert_xml_to_yaml(tmp_path: Path) -> None:
    source = FIXTURES / "data.xml"
    dest = tmp_path / "dest.yaml"

    assert convert(source, dest) == [dest]
    assert yaml.safe_load(dest.read_text(encoding="utf-8"))["project"]["items"] == [
        "json",
        "yaml",
        "toml",
        "xml",
    ]


def test_convert_directory_json_to_yaml_filters_source_extension(tmp_path: Path) -> None:
    source_dir = tmp_path / "source"
    dest_dir = tmp_path / "dest"
    source_dir.mkdir()
    write_json(source_dir / "first.json")
    write_json(source_dir / "second.json", {"other": True})
    write_yaml(source_dir / "ignored.yaml")

    outputs = convert(source_dir, dest_dir, src_ext="json", dst_ext="yaml")

    assert outputs == [dest_dir / "first.yaml", dest_dir / "second.yaml"]
    assert sorted(path.name for path in dest_dir.iterdir()) == ["first.yaml", "second.yaml"]
    assert yaml.safe_load((dest_dir / "first.yaml").read_text(encoding="utf-8")) == DATA
    assert yaml.safe_load((dest_dir / "second.yaml").read_text(encoding="utf-8")) == {"other": True}


def test_convert_directory_xml_to_json_filters_source_extension(tmp_path: Path) -> None:
    source_dir = tmp_path / "source"
    dest_dir = tmp_path / "dest"
    source_dir.mkdir()
    (source_dir / "first.xml").write_text((FIXTURES / "data.xml").read_text(encoding="utf-8"), encoding="utf-8")
    write_json(source_dir / "ignored.json")

    outputs = convert(source_dir, dest_dir, src_ext="xml", dst_ext="json")

    assert outputs == [dest_dir / "first.json"]
    assert sorted(path.name for path in dest_dir.iterdir()) == ["first.json"]
    assert json.loads((dest_dir / "first.json").read_text(encoding="utf-8"))["project"]["name"] == "magicmirror"


def test_cli_converts_serialization_file_and_prints_output_path(
    tmp_path: Path,
    capsys,
) -> None:
    source = tmp_path / "source.json"
    dest = tmp_path / "dest.yaml"
    write_json(source)

    assert main([str(source), str(dest)]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert yaml.safe_load(dest.read_text(encoding="utf-8")) == DATA


def test_cli_converts_xml_file_and_prints_output_path(
    tmp_path: Path,
    capsys,
) -> None:
    source = FIXTURES / "data.xml"
    dest = tmp_path / "dest.json"

    assert main([str(source), str(dest)]) == 0

    captured = capsys.readouterr()
    assert captured.out == f"{dest}\n"
    assert captured.err == ""
    assert json.loads(dest.read_text(encoding="utf-8"))["project"]["name"] == "magicmirror"


def test_cross_domain_conversion_raises_clear_error(tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    dest = tmp_path / "dest.png"
    write_json(source)

    try:
        convert(source, dest)
    except ValueError as exc:
        assert str(exc) == "Unsupported conversion from .json to .png"
    else:
        raise AssertionError("Expected cross-domain conversion to fail")


def test_serialization_rejects_image_options(tmp_path: Path) -> None:
    source = tmp_path / "source.json"
    dest = tmp_path / "dest.yaml"
    write_json(source)

    try:
        convert(source, dest, width=100)
    except ValueError as exc:
        assert str(exc) == "Image options are only supported for image conversions"
    else:
        raise AssertionError("Expected serialization conversion to reject image options")


def test_cross_domain_xml_to_image_raises_clear_error(tmp_path: Path) -> None:
    source = FIXTURES / "data.xml"
    dest = tmp_path / "dest.png"

    try:
        convert(source, dest)
    except ValueError as exc:
        assert str(exc) == "Unsupported conversion from .xml to .png"
    else:
        raise AssertionError("Expected cross-domain conversion to fail")


def test_committed_serialization_fixtures_are_valid() -> None:
    assert json.loads((FIXTURES / "data.json").read_text(encoding="utf-8"))["project"]["name"] == "magicmirror"
    assert yaml.safe_load((FIXTURES / "data.yaml").read_text(encoding="utf-8"))["project"]["name"] == "magicmirror"
    assert tomllib.loads((FIXTURES / "data.toml").read_text(encoding="utf-8"))["project"]["name"] == "magicmirror"
    assert xmltodict.parse((FIXTURES / "data.xml").read_text(encoding="utf-8"))["project"]["name"] == "magicmirror"
