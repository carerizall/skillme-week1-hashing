import hashlib
from pathlib import Path


def hash_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(4096):
            h.update(chunk)
    return h.hexdigest()


for path in sorted(Path("test_folder").iterdir()):
    if path.is_file():
        try:
            print(hash_file(path), path.name)
        except OSError as e:
            print("ERROR", path.name, e)
