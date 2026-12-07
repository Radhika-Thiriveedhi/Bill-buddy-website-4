import os
import uuid
from werkzeug.utils import secure_filename


def allowed_file(filename: str, allowed_extensions: set[str]) -> bool:
    """Return True when filename carries an allowed lowercase extension."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in allowed_extensions


def save_uploaded_file(file_storage, dest_folder: str, allowed_extensions: set[str], prefix: str = "") -> str | None:
    if not file_storage or not getattr(file_storage, "filename", ""):
        return None
    filename = secure_filename(file_storage.filename)
    if not filename or not allowed_file(filename, allowed_extensions):
        raise ValueError(f"Unsupported file type. Allowed: {', '.join(sorted(allowed_extensions))}")
    ext = filename.rsplit(".", 1)[1].lower()
    unique_name = f"{prefix}{uuid.uuid4().hex[:12]}.{ext}"
    os.makedirs(dest_folder, exist_ok=True)
    file_storage.save(os.path.join(dest_folder, unique_name))
    return unique_name


def safe_int(value, default: int = 0) -> int:
    """Convert query/form input to int safely, returning default on invalid values."""
    try:
        return int(value)
    except (ValueError, TypeError):
        return default
