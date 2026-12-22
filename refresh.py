import gzip
import json
import re
import sys
import tempfile
import urllib.request
from pathlib import Path

from google.protobuf.json_format import ParseDict
from grpc_tools import protoc

KEY = "9add655a78e96c4ec7a53ef89dccb557cb5d767489fac5e785d671a5a75d4da2"
ORDER = "rawxz mangarw klmanga rawlazy rawfree mangaraw".split()
UPSTREAM = "https://raw.githubusercontent.com/keiyoushi/extensions/repo/index.json"


def select(data):
    if data["signingKey"] != KEY:
        raise ValueError("Publisher changed")
    items = []
    for slug in ORDER:
        package = "eu.kanade.tachiyomi.extension.ja." + slug
        matches = [x for x in data["extensionList"]["extensions"] if x["packageName"] == package]
        if not matches:
            continue
        item, = matches
        source, = item["sources"]
        url = item["resources"]["apkUrl"]
        if source["language"] != "ja" or not re.fullmatch(
            r"https://github\.com/keiyoushi/extensions/releases/download/[\w.-]+/tachiyomi-ja\."
            + slug + "-v" + re.escape(item["versionName"]) + r"\.apk", url
        ):
            raise ValueError(package)
        items.append(item)
    if not items:
        raise ValueError("Empty catalog")
    return dict(name="kumahon", badgeLabel="kumahon", signingKey=KEY,
                contact=dict(website="https://github.com/Pedrubik2000/kumahon-extensions"),
                extensionList=dict(extensions=items))


def refresh():
    with urllib.request.urlopen(UPSTREAM, timeout=45) as response:
        data = select(json.load(response))
    with tempfile.TemporaryDirectory() as folder:
        if protoc.main(["protoc", "-I.", "--python_out=" + folder, "index.proto"]):
            raise RuntimeError("Schema failure")
        sys.path.insert(0, folder)
        from index_pb2 import Index
        message = ParseDict(data, Index())
        binary = bytearray(gzip.compress(message.SerializeToString(), mtime=0))
        binary[9] = 255
        Path("index.pb").write_bytes(binary)
        Path("index.json").write_bytes((json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())


if __name__ == "__main__":
    refresh()
