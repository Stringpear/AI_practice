"""기능 · 테스트 ID 검사의 공통 로직(테스트가 아니라 도구다).

`catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 이 모듈로
`notes/FEATURE_MAP.md`(매핑)와 테스트 파일의 주석이 어긋나는 곳을 찾는다.
ID 규칙은 CLAUDE.md 「이름 규칙」의 「기능 · 테스트 ID」다.

잡는 것:
  - ID 형식(F-{DOMAIN}-NNN · T-{DOMAIN}-NNN-{TYPE}-NNN)
  - 중복 ID
  - 테스트 ID의 DOMAIN · 번호가 그 행의 기능 ID와 다름
  - 매핑의 테스트 이름이 테스트 파일에 없음
  - 테스트 바로 위 주석의 ID가 매핑과 다름 · 주석에만 있고 매핑에 없는 ID
  - 매핑의 코드 파일(함수)이 없음 · 「공용」 표시가 「공용 코드」 표와 어긋남
  - 검증 기준 번호가 그 문제의 검증 기준 문서에 없음
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 테스트 칸 검사를 건너뛴다.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAP_PATH = ROOT / "notes" / "FEATURE_MAP.md"

DOMAINS = ("CATALOG", "PRICING", "PICKUP", "COMMON")
TYPES = ("FUNC", "REG", "INT", "PERF")

F_ID = re.compile(rf"^F-({'|'.join(DOMAINS)})-(\d{{3}})$")
T_ID = re.compile(rf"^T-({'|'.join(DOMAINS)})-(\d{{3}})-({'|'.join(TYPES)})-(\d{{3}})$")
# 주석에서 ID처럼 생긴 토막은 형식이 틀려도 찾아야 하므로 느슨하게 읽는다.
T_LOOSE = re.compile(r"\bT-[A-Za-z]+-\d+-[A-Za-z]+-\d+\b")
F_LOOSE = re.compile(r"\bF-[A-Za-z]+-\d+\b")
TEST_FILE = re.compile(r"^test_(\d+)_(\w+)\.py$")
CONTRACT_REF = re.compile(r"^CONTRACT-(\d+)\s+(\S+)$")

# 베이스라인 태그로 고정돼 주석에 ID를 더할 수 없는 테스트 파일(문제 1). 이름으로만 매핑과 맞춘다.
LEGACY_TEST_FILES = frozenset({"catalog/tests/test_1_features.py", "catalog/tests/test_1_problem.py"})


def _cells(line):
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _code_item(piece):
    """`path:func` (공용) → (path, func 또는 None, 공용 여부, 원문). 모양이 다르면 None."""
    match = re.match(r"^`([^`:]+)(?::([^`]+))?`(\s*\(공용\))?$", piece.strip())
    if not match:
        return None
    return match.group(1), match.group(2), bool(match.group(3)), piece.strip()


def parse_map(text):
    """매핑 문서를 읽는다. 돌려주는 값: (기능 행 목록, 공용 파일 집합, 모양 오류 목록)."""
    rows, shared, errors = [], set(), []
    section = None
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("## "):
            section = "shared" if "공용 코드" in stripped else "other"
            continue
        if not stripped.startswith("|") or set(stripped) <= set("|-: "):
            continue
        cells = _cells(stripped)
        if cells[0] == "기능 ID":
            section = "features"
            continue
        if cells[0] == "파일":
            continue
        if section == "shared":
            match = re.match(r"^`([^`]+)`$", cells[0])
            if match:
                shared.add(match.group(1))
            continue
        if section != "features" and section is not None:
            continue
        if len(cells) != 5:
            errors.append(f"FEATURE_MAP.md:{number}: 칸이 {len(cells)}개다(5개여야 한다: 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 번호)")
            continue
        f_id, name, code, tests, ref = cells
        row = {"line": number, "f_id": f_id, "name": name, "code": [], "tests": [], "bad": [], "ref": ref}
        for piece in filter(None, (p.strip() for p in code.split("<br>"))):
            item = _code_item(piece)
            if item is None:
                errors.append(f"FEATURE_MAP.md:{number}: 코드 칸 모양이 `파일:함수` 가 아니다: {piece}")
            else:
                row["code"].append(item)
        for piece in filter(None, (p.strip() for p in tests.split("<br>"))):
            match = re.match(r"^(\S+) → (test_\w+)$", piece)
            if match:
                row["tests"].append((match.group(1), match.group(2)))
            else:
                row["bad"].append(piece)
        ref_match = CONTRACT_REF.match(ref)
        row["problem"] = int(ref_match.group(1)) if ref_match else None
        row["number"] = ref_match.group(2) if ref_match else None
        rows.append(row)
    return rows, shared, errors


def scan_tests(root=ROOT):
    """test_<문제 번호>_<이름>.py 파일의 테스트마다 이름 · 위치 · 바로 위 주석의 ID를 모은다(ID 검사 파일은 뺀다)."""
    found = []
    for path in sorted(Path(root).glob("*/tests/test_*.py")):
        match = TEST_FILE.match(path.name)
        if not match or match.group(2) == "ids":
            continue
        rel = path.relative_to(root).as_posix()
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            def_match = re.match(r"^\s*def (test_\w+)\(", line)
            if not def_match:
                continue
            comment, back = [], index - 1
            while back >= 0 and lines[back].strip().startswith("#"):
                comment.append(lines[back])
                back -= 1
            comment_text = " ".join(reversed(comment))
            found.append(
                {
                    "name": def_match.group(1),
                    "path": rel,
                    "line": index + 1,
                    "problem": int(match.group(1)),
                    "legacy": rel in LEGACY_TEST_FILES,
                    "t_ids": T_LOOSE.findall(comment_text),
                    "f_ids": F_LOOSE.findall(comment_text),
                }
            )
    return found


def check_map(text, tests, root=ROOT, max_problem=9):
    """매핑 문서(text)와 scan_tests()의 결과가 어긋나는 곳을 한국어 문장 목록으로 돌려준다(없으면 빈 목록)."""
    root = Path(root)
    rows, shared, errors = parse_map(text)
    rows = [row for row in rows if row["problem"] is None or row["problem"] <= max_problem]
    tests = [t for t in tests if t["problem"] <= max_problem]

    seen_f, seen_t, id_to_name = {}, {}, {}
    for row in rows:
        where = f"FEATURE_MAP.md:{row['line']}"
        f_id = row["f_id"]
        f_match = F_ID.match(f_id)

        # 1) 기능 ID 형식 · 중복
        if not f_match:
            errors.append(f"{where}: 기능 ID 형식이 틀렸다: {f_id!r} (F-{{DOMAIN}}-NNN, DOMAIN은 {' · '.join(DOMAINS)})")
        if f_id in seen_f:
            errors.append(f"{where}: 기능 ID {f_id} 중복(앞의 줄 {seen_f[f_id]})")
        seen_f.setdefault(f_id, row["line"])

        # 2) 검증 기준 번호
        if row["ref"] == "새 기능":
            pass  # 검증 기준 표에 아직 번호가 없는 기능: 테스트를 만들 때 번호를 정한다
        elif row["problem"] is None:
            errors.append(f"{where}: 검증 기준 번호가 `CONTRACT-N 번호` 모양이 아니다: {row['ref']!r}")
        else:
            contract = root / "harness" / f"CONTRACT-{row['problem']}.md"
            if not contract.exists():
                errors.append(f"{where}: {contract.name} 파일이 없다")
            elif not re.search(rf"^\|\s*{re.escape(row['number'])}\s*\|", contract.read_text(encoding="utf-8"), re.M):
                errors.append(f"{where}: {contract.name}에 번호 {row['number']} 표 행이 없다")

        # 3) 코드 파일(함수) · 공용 표시
        for path, func, is_shared, raw in row["code"]:
            file = root / path
            if not file.is_file():
                errors.append(f"{where}: 코드 파일이 없다: {path}")
            elif func and func.split(".")[-1] not in file.read_text(encoding="utf-8"):
                errors.append(f"{where}: {path}에 {func} 이(가) 없다")
            if is_shared and path not in shared:
                errors.append(f"{where}: {path}에 「공용」을 붙였는데 「공용 코드」 표에 없다")

        # 4) 테스트 칸(빈 칸이면 건너뛴다)
        for raw in row["bad"]:
            errors.append(f"{where}: 테스트 칸 모양이 `테스트 ID → 이름` 이 아니다: {raw}")
        for t_id, name in row["tests"]:
            t_match = T_ID.match(t_id)
            if not t_match:
                errors.append(f"{where}: 테스트 ID 형식이 틀렸다: {t_id!r} (T-{{DOMAIN}}-NNN-{{TYPE}}-NNN, TYPE은 {' · '.join(TYPES)})")
            elif f_match and (t_match.group(1), t_match.group(2)) != (f_match.group(1), f_match.group(2)):
                errors.append(f"{where}: 테스트 ID {t_id}의 DOMAIN · 번호가 기능 ID {f_id}와 다르다")
            if t_id in seen_t:
                errors.append(f"{where}: 테스트 ID {t_id} 중복(앞의 줄 {seen_t[t_id]})")
            seen_t.setdefault(t_id, row["line"])
            id_to_name[t_id] = name

            found = [t for t in tests if t["name"] == name]
            if not found:
                errors.append(f"{where}: 테스트 {name} 을(를) 테스트 파일에서 찾을 수 없다(ID {t_id})")
                continue
            for test in found:
                if test["legacy"]:
                    continue  # 베이스라인으로 고정된 파일: 주석에 ID가 없고, 이름으로만 맞춘다
                at = f"{test['path']}:{test['line']}"
                if test["t_ids"] != [t_id]:
                    errors.append(f"{at}: {name} 위 주석의 테스트 ID가 매핑과 다르다(매핑 {t_id}, 주석 {test['t_ids'] or '없음'})")
                if f_id not in test["f_ids"]:
                    errors.append(f"{at}: {name} 위 주석에 기능 ID {f_id} 가 없다(주석 {test['f_ids'] or '없음'})")

    # 5) 주석에만 있는 ID · 다른 테스트의 ID를 쓴 주석
    for test in tests:
        at = f"{test['path']}:{test['line']}"
        for t_id in test["t_ids"]:
            if t_id not in id_to_name:
                errors.append(f"{at}: 주석의 테스트 ID {t_id} 가 매핑에 없다({test['name']})")
            elif id_to_name[t_id] != test["name"]:
                errors.append(f"{at}: 주석의 {t_id} 는 매핑에서 {id_to_name[t_id]} 의 ID인데 {test['name']} 위에 적혀 있다")
    return errors


def check_files(max_problem=9):
    """실제 매핑 문서와 테스트 파일을 검사한다. max_problem 이하 문제의 행 · 테스트만 본다."""
    if not MAP_PATH.is_file():
        return [f"{MAP_PATH.relative_to(ROOT).as_posix()} 파일이 없다"]
    return check_map(MAP_PATH.read_text(encoding="utf-8"), scan_tests(ROOT), ROOT, max_problem)
