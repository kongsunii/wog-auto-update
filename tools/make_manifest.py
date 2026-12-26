"""files/ 폴더를 읽어 manifest.json을 다시 만든다. GitHub Actions가 자동 실행.

버전: 이번에 Push한 커밋 중 메시지가 'v22.00 ...' 또는 '22.00 ...'처럼 시작하는 게 있으면 그 버전(여러 개면 마지막 것),
없으면 지금 버전을 그대로 둔다.
files/에 없고 url이 있는 항목(Release에 올린 큰 파일)은 그대로 유지한다.
"""
import fnmatch, hashlib, json, os, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES, MANIFEST = ROOT / "files", ROOT / "manifest.json"

old = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
ignore = [s.strip() for s in (ROOT / "manifest-ignore.txt").read_text(encoding="utf-8-sig").splitlines()
          if s.strip() and not s.startswith("#")]

entries = {}
for f in FILES.rglob("*"):
    rel = f.relative_to(FILES).as_posix()
    if f.is_file() and not any(fnmatch.fnmatchcase(rel, p) for p in ignore):
        entries[rel] = {"path": rel, "sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
for e in old["files"]:
    # 예전 추출기가 저장소 폴더째로 뽑은 잘못된 경로(files/..., .git/..., _release/...)는 버림
    if e.get("url") and e["path"] not in entries and not re.match(r"(files|\.git|_release)/", e["path"]):
        entries[e["path"]] = e
if not entries:
    sys.exit("files/ 가 비어 있어 중단")

before = {e["path"]: e for e in old["files"]}
version = old["version"]
for msg in json.loads(os.environ.get("COMMIT_MSGS") or "[]") or []:
    if m := re.match(r"v?(\d+(?:\.\d+)+)(?!\S)", msg):
        version = m[1]
if entries == before and version == old["version"]:
    print("변경 없음"); sys.exit()

for p in sorted(entries.keys() | before.keys()):
    if entries.get(p) != before.get(p):
        print("추가" if p not in before else "삭제" if p not in entries else "변경", p)
old["version"], old["files"] = version, [entries[p] for p in sorted(entries)]
MANIFEST.write_text(json.dumps(old, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("버전", version)
