import hashlib


def get_file_hash(file) -> str:
    current_position = file.tell()
    file.seek(0)
    digest = hashlib.md5(file.getvalue()).hexdigest()
    file.seek(current_position)
    return digest


def get_file_size_mb(file) -> float:
    return file.size / (1024 * 1024)
