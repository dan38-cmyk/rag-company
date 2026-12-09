"""Download and verify the pinned free embedding files for this demo."""
import hashlib
import os
from pathlib import Path
import urllib.request

from rag_app.vector import MODEL_REVISION

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get('RAG_RUNTIME', str(ROOT / 'runtime')))
BASE = ('https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/'
        + MODEL_REVISION + '/')
FILES = {
    'tokenizer.json': ('tokenizer.json', 'be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037'),
    'model.onnx': ('onnx/model.onnx', '6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452'),
}


def digest(path):
    """Hash in chunks so the model is not loaded into memory."""
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    directory = RUNTIME / 'embedding-model'
    directory.mkdir(parents=True, exist_ok=True)
    for local_name, (remote_name, expected) in FILES.items():
        target = directory / local_name
        if target.exists() and digest(target) == expected:
            print(f'{local_name}: verified')
            continue
        temporary = directory / (local_name + '.download')
        request = urllib.request.Request(BASE + remote_name, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(request, timeout=120) as response, temporary.open('wb') as output:
                while chunk := response.read(1024 * 1024):
                    output.write(chunk)
            if digest(temporary) != expected:
                raise ValueError(f'{local_name}: downloaded file failed SHA-256 verification')
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        print(f'{local_name}: downloaded and verified')


if __name__ == '__main__':
    main()
