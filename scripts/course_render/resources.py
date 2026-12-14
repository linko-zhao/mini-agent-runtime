"""Read declared, candidate-local resources and produce inert embedded URLs."""

import base64
import json
import re
import warnings
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET


@dataclass(frozen=True)
class Target:
    url: str
    file: Path | None = None
    fragment: str = ""

    @property
    def key(self):
        return (self.file, self.fragment) if self.file else self.url


def load_json(path):
    def object_from_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON field: {key}")
            result[key] = value
        return result

    def reject_constant(value):
        raise ValueError(f"invalid JSON number: {value}")

    try:
        return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_from_pairs,
                          parse_constant=reject_constant)
    except (ValueError, OSError) as error:
        raise ValueError(f"{path}: {error}") from error


def decode(value):
    if re.search(r"%(?![0-9a-fA-F]{2})", value):
        raise ValueError("malformed URL encoding")
    decoded = unquote(value, errors="strict")
    if any(ord(character) < 32 or ord(character) == 127 for character in decoded):
        raise ValueError("URL contains a control character")
    return decoded


def local_file(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root):
        raise ValueError("resource escapes candidate directory")
    if not path.is_file():
        raise ValueError(f"missing local resource: {name}")
    return path


def resolve_target(root, url):
    decode(url)
    if url != url.strip() or "\\" in url:
        raise ValueError("invalid URL")
    parts = urlsplit(url)
    if parts.scheme in {"https", "http"} and parts.hostname:
        return Target(url)
    if parts.scheme or parts.netloc or url.startswith("//") or "?" in url.split("#", 1)[0]:
        raise ValueError("unsupported or dangerous URL")
    fragment = decode(parts.fragment)
    if not parts.path:
        if not fragment:
            raise ValueError("expected a local anchor or resource")
        return Target(url, fragment=fragment)
    name = decode(parts.path)
    if name.startswith("/") or "\\" in name or ":" in name:
        raise ValueError("expected a relative resource path")
    return Target(url, local_file(root, name), fragment)


SVG_NS = "{http://www.w3.org/2000/svg}"
SVG_ELEMENTS = set("svg g defs title desc path line polyline polygon rect circle ellipse text tspan marker".split())
SVG_ATTRS = set("""
    id viewBox width height x x1 x2 y y1 y2 cx cy r rx ry d points dx dy transform
    preserveAspectRatio fill fill-opacity fill-rule stroke stroke-width stroke-dasharray
    stroke-opacity stroke-linecap stroke-linejoin opacity text-anchor dominant-baseline
    font-size font-family font-weight marker-start marker-mid marker-end refX refY
    markerWidth markerHeight markerUnits orient role aria-label aria-labelledby aria-describedby
""".split())


def validate_svg(data):
    text = data.decode("utf-8-sig")
    # ElementTree drops processing instructions and expands internal entities by default.
    text = re.sub(r"\A\s*<\?xml\s+[^?]*\?>", "", text, count=1)
    if "<?" in text or re.search(r"<!\s*(?:DOCTYPE|ENTITY)", text, re.I):
        raise ValueError("unsafe SVG declaration")
    root = ET.fromstring(text)
    if root.tag != SVG_NS + "svg":
        raise ValueError("expected an SVG document")
    for element in root.iter():
        if not element.tag.startswith(SVG_NS) or element.tag[len(SVG_NS):] not in SVG_ELEMENTS:
            raise ValueError(f"unsafe SVG element: {element.tag}")
        for name, value in element.attrib.items():
            if name not in SVG_ATTRS or (
                ("url" in value.lower() or "\\" in value)
                and not re.fullmatch(r"url\(#[\w.-]+\)", value)
            ):
                raise ValueError(f"unsafe SVG attribute: {name}")


RASTER = {
    ".png": ("image/png", "PNG"),
    ".jpg": ("image/jpeg", "JPEG"),
    ".jpeg": ("image/jpeg", "JPEG"),
    ".gif": ("image/gif", "GIF"),
}
TEXT_EXTENSIONS = {".md", ".txt", ".json", ".go", ".sh", ".csv", ".log"}


def data_url(media, data):
    return f"data:{media};base64,{base64.b64encode(data).decode('ascii')}"


def validate_raster(data, format_name):
    from PIL import Image, ImageSequence

    try:
        with warnings.catch_warnings(), BytesIO(data) as stream:
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(stream, formats=[format_name]) as image:
                image.verify()
            stream.seek(0)
            with Image.open(stream, formats=[format_name]) as image:
                for frame in ImageSequence.Iterator(image):
                    frame.load()
    except (OSError, SyntaxError, Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ValueError(f"invalid {format_name} image: {error}") from error


def embed(target, *, image=False):
    path = target.file
    suffix = path.suffix.lower()
    data = path.read_bytes()
    if suffix == ".svg":
        try:
            validate_svg(data)
        except ET.ParseError as error:
            raise ValueError(f"invalid SVG: {error}") from error
        media = "image/svg+xml"
    elif suffix in RASTER:
        media, format_name = RASTER[suffix]
        validate_raster(data, format_name)
    elif image or suffix not in TEXT_EXTENSIONS:
        raise ValueError(f"unsupported attachment type: {suffix or '(none)'}")
    else:
        data.decode("utf-8")
        media = "text/plain;charset=utf-8"
    return data_url(media, data)
