"""files/ 폴더를 읽어 manifest.json을 다시 만든다. GitHub Actions가 자동 실행.

버전: 커밋 메시지가 'v22.00 ...' 또는 '22.00 ...'처럼 시작하면 그 버전, 아니면 끝자리 +1 (21.03 -> 21.04).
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
m = re.match(r"v?(\d+(?:\.\d+)+)(?!\S)", os.environ.get("COMMIT_MSG", ""))
if entries == before and not (m and m[1] != old["version"]):
    print("변경 없음"); sys.exit()

if m:
    version = m[1]
else:
    major, minor = old["version"].rsplit(".", 1)
    if set(minor) == {"9"}:
        sys.exit(f"버전 {old['version']} 다음 번호는 커밋 메시지에 'v22.00'처럼 직접 적어주세요")
    version = f"{major}.{int(minor) + 1:0{len(minor)}d}"

for p in sorted(entries.keys() | before.keys()):
    if entries.get(p) != before.get(p):
        print("추가" if p not in before else "삭제" if p not in entries else "변경", p)
old["version"], old["files"] = version, [entries[p] for p in sorted(entries)]
MANIFEST.write_text(json.dumps(old, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print("버전", version)
