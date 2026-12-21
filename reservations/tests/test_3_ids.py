"""기능 · 테스트 ID 검사 — 문제 1 · 2 · 3의 행까지.

notes/FEATURE_MAP.md(매핑)와 테스트 파일의 주석이 어긋나는 곳을 잡는다. 공통 로직은 catalog/tests/ids.py,
검사가 틀린 매핑을 잡는지 보는 테스트는 catalog/tests/test_2_ids.py에 있다.
테스트 칸이 빈 행(아직 테스트를 만들기 전인 기능)은 건너뛴다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids


class RealMapTests(SimpleTestCase):
    # 기능 · 테스트 ID: 매핑과 테스트 주석이 어긋나지 않는다 (문제 1 · 2 · 3)
    def test_ids_real_map_matches_tests_up_to_problem_3(self):
        errors = ids.check_files(max_problem=3)
        self.assertEqual(errors, [], "매핑과 테스트가 어긋난 곳 %d개:\n%s" % (len(errors), "\n".join(errors)))

    # 기능 · 테스트 ID: 픽업 예약 기능은 PICKUP, 회원가 기능은 PRICING 영역 ID를 쓴다
    def test_ids_pickup_and_pricing_rows_use_their_domain(self):
        rows, _shared, _errors = ids.parse_map(ids.MAP_PATH.read_text(encoding="utf-8"))
        wrong = []
        for row in rows:
            code = " ".join(path for path, _func, _shared_flag, _raw in row["code"])
            if row["f_id"].startswith("F-PICKUP-") and "reservations/" not in code:
                wrong.append(f"{row['f_id']}: 코드 칸에 reservations/ 파일이 없다")
            if row["f_id"].startswith("F-PRICING-") and "reservations/" in code:
                wrong.append(f"{row['f_id']}: 회원가 기능의 코드 칸에 reservations/ 파일이 있다")
        self.assertEqual(wrong, [], "영역과 코드가 어긋난 행:\n" + "\n".join(wrong))
