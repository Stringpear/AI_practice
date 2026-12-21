"""기능 · 테스트 ID 검사 — 문제 1 · 2의 행까지.

notes/FEATURE_MAP.md(매핑)와 테스트 파일의 주석이 어긋나는 곳을 잡는다. 공통 로직은 catalog/tests/ids.py.
앞쪽 테스트는 실제 매핑 문서를 검사하고, 뒤쪽 테스트는 일부러 틀린 매핑을 넣어 검사가 그 틀림을 잡는지 본다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

HEADER = (
    "| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |\n"
    "|---|---|---|---|---|\n"
)
SHARED = "\n## 공용 코드\n\n| 파일 | 왜 |\n|---|---|\n| `bakery/settings.py` | 모든 요청 |\n"


def make_map(f_id="F-CATALOG-001", tests="T-CATALOG-001-FUNC-001 → test_x_alpha", code="`catalog/views.py:product_list`", ref="CONTRACT-1 R1"):
    return HEADER + f"| {f_id} | 기능 이름 | {code} | {tests} | {ref} |\n" + SHARED


def fake_test(name="test_x_alpha", t_ids=("T-CATALOG-001-FUNC-001",), f_ids=("F-CATALOG-001",), legacy=False, problem=2):
    return {
        "name": name,
        "path": f"catalog/tests/test_{problem}_features.py",
        "line": 10,
        "problem": problem,
        "legacy": legacy,
        "t_ids": list(t_ids),
        "f_ids": list(f_ids),
    }


class RealMapTests(SimpleTestCase):
    # 기능 · 테스트 ID: 매핑과 테스트 주석이 어긋나지 않는다 (문제 1 · 2)
    def test_ids_real_map_matches_tests_up_to_problem_2(self):
        errors = ids.check_files(max_problem=2)
        self.assertEqual(errors, [], "매핑과 테스트가 어긋난 곳 %d개:\n%s" % (len(errors), "\n".join(errors)))


class CatchesMistakesTests(SimpleTestCase):
    def errors(self, text, tests):
        return ids.check_map(text, tests, ids.ROOT)

    def assertCaught(self, errors, word):
        self.assertTrue(any(word in e for e in errors), f"「{word}」를 잡아야 하는데 못 잡았다: {errors}")

    # 기능 · 테스트 ID: 올바른 매핑은 오류가 없다
    def test_ids_valid_map_has_no_errors(self):
        self.assertEqual(self.errors(make_map(), [fake_test()]), [])

    # 기능 · 테스트 ID: 테스트 칸이 빈 행은 건너뛴다
    def test_ids_empty_test_cell_is_skipped(self):
        self.assertEqual(self.errors(make_map(tests=""), []), [])

    # 기능 · 테스트 ID: ID 형식이 틀리면 잡는다
    def test_ids_bad_format_is_caught(self):
        self.assertCaught(self.errors(make_map(f_id="F-CATALOG-1"), [fake_test()]), "기능 ID 형식")
        self.assertCaught(self.errors(make_map(f_id="F-PRICE-001"), [fake_test()]), "기능 ID 형식")
        self.assertCaught(self.errors(make_map(tests="T-CATALOG-001-FAST-001 → test_x_alpha"), [fake_test()]), "테스트 ID 형식")

    # 기능 · 테스트 ID: 중복 ID를 잡는다
    def test_ids_duplicates_are_caught(self):
        text = make_map()
        row = text.splitlines()[2]
        doubled = text.replace(row + "\n", row + "\n" + row + "\n", 1)
        errors = self.errors(doubled, [fake_test()])
        self.assertCaught(errors, "기능 ID F-CATALOG-001 중복")
        self.assertCaught(errors, "테스트 ID T-CATALOG-001-FUNC-001 중복")

    # 기능 · 테스트 ID: 테스트 ID가 그 행의 기능 ID와 다르면 잡는다
    def test_ids_test_id_must_follow_feature_id(self):
        errors = self.errors(make_map(tests="T-PRICING-001-FUNC-001 → test_x_alpha"), [fake_test(t_ids=("T-PRICING-001-FUNC-001",))])
        self.assertCaught(errors, "기능 ID F-CATALOG-001와 다르다")

    # 기능 · 테스트 ID: 매핑의 테스트가 테스트 파일에 없으면 잡는다
    def test_ids_missing_test_is_caught(self):
        self.assertCaught(self.errors(make_map(), []), "찾을 수 없다")

    # 기능 · 테스트 ID: 테스트 주석의 ID가 매핑과 다르면 잡는다
    def test_ids_comment_mismatch_is_caught(self):
        wrong = fake_test(t_ids=("T-CATALOG-001-FUNC-002",))
        errors = self.errors(make_map(), [wrong])
        self.assertCaught(errors, "주석의 테스트 ID가 매핑과 다르다")
        self.assertCaught(errors, "매핑에 없다")
        self.assertCaught(self.errors(make_map(), [fake_test(t_ids=())]), "주석의 테스트 ID가 매핑과 다르다")
        self.assertCaught(self.errors(make_map(), [fake_test(f_ids=())]), "기능 ID F-CATALOG-001 가 없다")

    # 기능 · 테스트 ID: 고정된 문제 1 테스트 파일은 주석에 ID가 없어도 이름으로 맞춘다
    def test_ids_legacy_file_matches_by_name_only(self):
        legacy = fake_test(t_ids=(), f_ids=(), legacy=True, problem=1)
        self.assertEqual(self.errors(make_map(), [legacy]), [])

    # 기능 · 테스트 ID: 다른 테스트의 ID를 쓴 주석을 잡는다
    def test_ids_comment_with_other_tests_id_is_caught(self):
        other = fake_test(name="test_x_beta")
        errors = self.errors(make_map(), [fake_test(), other])
        self.assertCaught(errors, "의 ID인데 test_x_beta 위에 적혀 있다")

    # 기능 · 테스트 ID: 없는 코드 파일 · 어긋난 「공용」 표시를 잡는다
    def test_ids_code_column_mistakes_are_caught(self):
        self.assertCaught(self.errors(make_map(code="`catalog/nothing.py:f`"), [fake_test()]), "코드 파일이 없다")
        self.assertCaught(self.errors(make_map(code="`catalog/views.py:no_such_function`"), [fake_test()]), "이(가) 없다")
        self.assertCaught(self.errors(make_map(code="`catalog/views.py:product_list` (공용)"), [fake_test()]), "「공용 코드」 표에 없다")
        self.assertEqual(self.errors(make_map(code="`bakery/settings.py:MEMBER_DISCOUNT_RATES` (공용)"), [fake_test()]), [])

    # 기능 · 테스트 ID: 검증 기준 번호가 그 문제의 검증 기준에 없으면 잡는다
    def test_ids_contract_ref_mistakes_are_caught(self):
        self.assertCaught(self.errors(make_map(ref="CONTRACT-1 Z9"), [fake_test()]), "표 행이 없다")
        self.assertCaught(self.errors(make_map(ref="문제 1 R1"), [fake_test()]), "검증 기준 번호가")
