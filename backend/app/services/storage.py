ALLOWED_AUDIO = {
    "audio/webm": "webm", "audio/ogg": "ogg", "audio/wav": "wav", "audio/mpeg": "mp3",
}

def normalize_mime(value: str) -> str:
    return value.split(";", 1)[0].strip().lower()

def extension_for(mime_type: str) -> str:
    normalized = normalize_mime(mime_type)
    if normalized not in ALLOWED_AUDIO:
        raise ValueError("Unsupported audio MIME")
    return ALLOWED_AUDIO[normalized]
