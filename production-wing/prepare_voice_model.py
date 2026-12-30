"""One-time verified download and safe unpack of the approved Kokoro stock voice pack."""
import argparse, hashlib, pathlib, tarfile, tempfile, urllib.request
URL="https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/kokoro-multi-lang-v1_0.tar.bz2"
SHA256="554078e536e7f426be00f3bda601307dbc26b3baa3607af962abe61fe167c25c"
FOLDER="kokoro-multi-lang-v1_0"
def prepare(destination):
    dest=pathlib.Path(destination).resolve(); dest.mkdir(parents=True,exist_ok=True)
    result=dest/FOLDER
    if result.exists(): raise FileExistsError(result)
    with tempfile.TemporaryDirectory(dir=dest) as stage:
        stage=pathlib.Path(stage); archive=stage/"model.tar.bz2"; h=hashlib.sha256(); total=0
        with urllib.request.urlopen(URL,timeout=60) as response, archive.open("wb") as f:
            while chunk:=response.read(1024*1024):
                total+=len(chunk)
                if total>500*1024*1024: raise ValueError("download exceeds expected size bound")
                h.update(chunk);f.write(chunk)
        if h.hexdigest()!=SHA256: raise ValueError("model archive checksum differs from reviewed snapshot")
        # Stream once; reject links, absolute paths, traversal and unexpected root.
        unpack=stage/"unpacked"; unpack.mkdir()
        with tarfile.open(archive,"r|bz2") as tar:
            size=0
            for member in tar:
                p=pathlib.PurePosixPath(member.name)
                if (not p.parts or p.parts[0]!=FOLDER or p.is_absolute() or ".." in p.parts
                    or not (member.isfile() or member.isdir())):
                    raise ValueError("unsafe archive entry")
                size+=member.size
                if size>800*1024*1024: raise ValueError("unpacked size exceeds bound")
                tar.extract(member,path=unpack,filter="data")
        from neural_voice import check_model, digest, MODEL_SHA256, tree_digest, PHONEME_SHA256
        check_model(unpack/FOLDER)
        if ({f:digest(unpack/FOLDER/f) for f in MODEL_SHA256}!=MODEL_SHA256 or tree_digest(unpack/FOLDER/"espeak-ng-data")!=PHONEME_SHA256):
            raise ValueError("model contents differ from reviewed snapshot")
        (unpack/FOLDER).rename(result)
    return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination",help="model directory on your computer; weights are not stored in Git")
    print(prepare(p.parse_args().destination))
