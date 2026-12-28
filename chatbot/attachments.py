"""What the + button accepts, and how pictures are prepared for the vision model."""
import base64
import io

from . import images

IMAGE_EXT = ("png", "jpg", "jpeg", "webp", "gif", "bmp")
DOC_EXT = ("pdf", "docx", "txt", "md", "csv", "json", "py", "js", "html", "css", "java", "c", "cpp", "sql", "xml", "yaml", "yml")
FILE_TYPES = list(IMAGE_EXT) + list(DOC_EXT)
MAX_SIDE = 1280              # pictures are shrunk to this before being sent to the model
MAX_IMAGES_PER_MESSAGE = 4
VISION_MODEL = "qwen/qwen3.8-27b"


class AttachmentError(Exception):
    """User-friendly attachment failure."""


def is_image(name: str) -> bool:
    return name.lower().rsplit(".", 1)[-1] in IMAGE_EXT


def prepare_image(data: bytes) -> bytes:
    """Open any common picture format, flatten transparency, shrink, return JPEG bytes."""
    try:
        from PIL import Image, ImageOps
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img)
        if getattr(img, "is_animated", False):
            img.seek(0)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[-1])
            img = bg
        else:
            img = img.convert("RGB")
        img.thumbnail((MAX_SIDE, MAX_SIDE))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=88)
        return out.getvalue()
    except Exception as e:
        raise AttachmentError("That picture could not be read. Try a PNG or JPG file.") from e


def save_picture(data: bytes) -> str:
    """Prepare + store an uploaded picture; returns the stored file name."""
    return images.save_image(prepare_image(data), "jpg")


def data_url(name: str) -> str | None:
    raw = images.load_image(name)
    return None if raw is None else "data:image/jpeg;base64," + base64.b64encode(raw).decode()
