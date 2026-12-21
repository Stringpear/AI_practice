"""문제 3 픽업 예약 — 회귀 테스트(지킬 기능). 고치기 전과 고친 뒤 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호는 harness/CONTRACT-3.md 「지킬 기능」 표의 번호다. 각 테스트 바로 위 주석은 그 표의 기능 이름과 기능 · 테스트 ID다.
CLAUDE.md 「테스트 표준」: 체크리스트 기능 한 줄(기능 ID) × TYPE마다 테스트 하나, 정답 데이터셋 한 줄은 subTest 한 행이다.
공통 조건: 본점 08:00~20:00, 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개) · 소금빵(한도 행 없음 = 기본 20개), 지금 = 2026-12-01(화) 14:00 서울 시각.
픽업 날짜는 화~토요일로 잡는다(월요일 · 일요일은 재현 테스트 C1이 맡는다). 예외: 우선순위 두 행은 수량 · 날짜 안내가 휴무 판정보다 먼저라 월요일을 써도 결과가 같다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity, Notification, Reservation
from reservations.tests.flow import at, frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"
SLUG = "walnut-campagne"
SALT = "salt-bread"
STATUS_PAGE = "/reservations/new/"

MSG_RP5 = "한 번에 1~10개까지 예약할 수 있습니다."
MSG_RP4 = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."
MSG_RP2 = "픽업 시각은 08:00~19:30 사이여야 합니다."
MSG_RP3 = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."


def msg_rp6(left):
    return f"선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 {left}개)."


def row(label, quantity, date, time, want, existing=(), slug=SLUG, store="store"):
    """정답 데이터셋 한 줄. want = None이면 예약 완료, 문자열이면 그 안내로 거절.
    existing = 이미 저장된 예약 [(수량, '2026-12-02 11:00'[, 상품 slug])] (본점)."""
    return {"label": label, "quantity": quantity, "date": date, "time": time, "want": want, "existing": existing, "slug": slug, "store": store}


class PickupTestCase(TestCase):
    """본점 · 호두 깜빠뉴(하루 한도 12개) · 소금빵(한도 행 없음)을 미리 만들어 둔 바탕. 도우미는 제공 도구(flow · factories)를 감싼 것뿐이다."""

    def setUp(self):
        cake = make_category("빵", "bread", display_order=1)
        self.walnut = make_product("호두 깜빠뉴", cake, slug=SLUG)
        self.salt = make_product("소금빵", cake, slug=SALT)
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)
        DailyCapacity.objects.create(store=self.store, product=self.walnut, daily_limit=12)

    def given(self, existing=()):
        """행마다 데이터를 새로 깐다: 앞 행의 예약을 지우고 이미 저장된 예약을 만든다."""
        Reservation.objects.all().delete()
        for item in existing:
            quantity, pickup = item[0], item[1]
            product = self.salt if len(item) > 2 and item[2] == SALT else self.walnut
            Reservation.objects.create(store=self.store, product=product, quantity=quantity, pickup_at=at(pickup), created_at=at("2026-11-30 10:00"))

    def book(self, spec, now=NOW):
        with frozen_now(now):
            return reserve(self.client, getattr(self, spec["store"]), spec["slug"], spec["quantity"], spec["date"], spec["time"])

    def then(self, spec, result):
        """보이는 결과: 안내 문구 · 예약 완료 여부 · 저장된 예약 수 · 알림 수."""
        where = f"{spec['label']} ({spec['date']} {spec['time']} {spec['quantity']}개)"
        before = len(spec["existing"])
        saved = saved_counts()
        if spec["want"] is None:
            self.assertTrue(result["ok"], f"{where} → 예약 완료여야 하는데 「{result['message']}」")
            self.assertEqual(saved, {"reservations": before + 1, "notifications": 1}, f"{where} → 예약 {before + 1}건 · 알림 1건이어야 하는데 {saved}")
        else:
            self.assertEqual(result["message"], spec["want"], f"{where} → 안내 「{spec['want']}」여야 하는데 「{result['message']}」")
            self.assertFalse(result["ok"], f"{where} → 거절이어야 하는데 예약 완료")
            self.assertEqual(saved, {"reservations": before, "notifications": 0}, f"{where} → 거절은 아무것도 저장하지 않아야 하는데(예약 {before}건 · 알림 0건) {saved}")

    def run_rows(self, rows):
        for spec in rows:
            with self.subTest(spec["label"]):
                self.given(spec["existing"])  # Given: 이미 저장된 예약
                result = self.book(spec)  # When: 예약 화면에서 예약
                self.then(spec, result)  # Then: 안내 문구와 저장된 수


class OkTests(PickupTestCase):
    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saved_with_one_notification(self):
        for label, quantity, date, time in [("12-02 11:00 2개", 2, "2026-12-02", "11:00"), ("12-03 15:00 3개", 3, "2026-12-03", "15:00")]:
            with self.subTest(label):
                spec = row(label, quantity, date, time, None)
                self.given()  # Given: 예약이 없는 본점
                result = self.book(spec)  # When: 규칙을 지킨 예약
                self.then(spec, result)  # Then: 예약 완료 · 예약 1건 · 알림 1건
                text = Notification.objects.get().message
                for needle in ("본점", "호두 깜빠뉴", f"{quantity}개"):
                    self.assertIn(needle, text, f"{label} → 매장 알림에 「{needle}」이(가) 있어야 하는데 알림은 「{text}」")
                self.assertRegex(result["message"], r"^예약 완료: 확인 번호 P\d{5}$", f"{label} → 예약 완료 문구가 아니다: 「{result['message']}」")


class OpeningHoursTests(PickupTestCase):
    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_opening_hours_boundaries(self):
        self.run_rows(
            [
                row("08:00 여는 시각", 2, "2026-12-02", "08:00", None),
                row("19:30 마감 30분 전", 2, "2026-12-02", "19:30", None),
                row("07:59 여는 시각 1분 전", 2, "2026-12-02", "07:59", MSG_RP2),
                row("19:31 마감 30분 전 1분 뒤", 2, "2026-12-02", "19:31", MSG_RP2),
                row("19:45", 2, "2026-12-02", "19:45", MSG_RP2),
            ]
        )


class LeadTimeTests(PickupTestCase):
    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_two_hours_lead_boundaries(self):
        self.run_rows(
            [
                row("오늘 16:00 정확히 2시간 뒤", 2, "2026-12-01", "16:00", None),
                row("오늘 15:59 2시간 1분 전", 2, "2026-12-01", "15:59", MSG_RP3),
                row("오늘 15:30", 2, "2026-12-01", "15:30", MSG_RP3),
            ]
        )


class DateRangeTests(PickupTestCase):
    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_seven_day_boundaries(self):
        self.run_rows(
            [
                row("12-08 7일째", 2, "2026-12-08", "11:00", None),
                row("12-09 8일째", 2, "2026-12-09", "11:00", MSG_RP4),
                row("11-30 어제", 2, "2026-11-30", "11:00", MSG_RP4),
            ]
        )


class QuantityTests(PickupTestCase):
    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_boundaries(self):
        self.run_rows(
            [
                row("1개", 1, "2026-12-02", "11:00", None),
                row("10개", 10, "2026-12-02", "11:00", None),
                row("11개", 11, "2026-12-02", "11:00", MSG_RP5),
                row("0개", 0, "2026-12-02", "11:00", MSG_RP5),
            ]
        )


class DailyLimitTests(PickupTestCase):
    """같은 시각에 몰린 예약. 시각이 다른 예약의 합계는 재현 테스트 C2가 맡는다."""

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_limit_boundaries(self):
        at11 = "2026-12-02 11:00"
        self.run_rows(
            [
                row("10개 있을 때 같은 시각 2개(12개 딱 채움)", 2, "2026-12-02", "11:00", None, existing=[(10, at11)]),
                row("10개 있을 때 같은 시각 3개(13개)", 3, "2026-12-02", "11:00", msg_rp6(2), existing=[(10, at11)]),
                row("12개 있을 때 1개", 1, "2026-12-02", "11:00", msg_rp6(0), existing=[(12, at11)]),
                row("다른 날(12-03) 10개는 세지 않는다", 10, "2026-12-02", "11:00", None, existing=[(10, "2026-12-03 11:00")]),
                row("다른 상품 12개는 세지 않는다", 10, "2026-12-02", "11:00", None, existing=[(12, at11, SALT)]),
                row("한도 행 없는 상품 10 + 10개(기본 20개 딱 채움)", 10, "2026-12-02", "11:00", None, existing=[(10, at11, SALT)], slug=SALT),
                row("한도 행 없는 상품 20 + 1개", 1, "2026-12-02", "11:00", msg_rp6(0), existing=[(20, at11, SALT)], slug=SALT),
            ]
        )


class PriorityTests(PickupTestCase):
    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_highest_priority_notice_only(self):
        self.run_rows(
            [
                row("수량 11개 + 12-09(날짜 범위) → 수량", 11, "2026-12-09", "11:00", MSG_RP5),
                row("12-09 07:00(날짜 범위 + 영업시간) → 날짜 범위", 2, "2026-12-09", "07:00", MSG_RP4),
                row("오늘 07:00(영업시간 + 2시간) → 영업시간", 2, "2026-12-01", "07:00", MSG_RP2),
                row("오늘 15:00 + 이미 10개 + 3개(2시간 + 한도) → 2시간", 3, "2026-12-01", "15:00", MSG_RP3, existing=[(10, "2026-12-01 15:00")]),
                row("월요일 12-07 11개(휴무 + 수량) → 수량", 11, "2026-12-07", "11:00", MSG_RP5),
                row("월요일 12-14(휴무 + 날짜 범위) → 날짜 범위", 2, "2026-12-14", "11:00", MSG_RP4),
            ]
        )


class StatusTableTests(PickupTestCase):
    """예약 화면 아래 「예약 현황」 표."""

    def table(self, html):
        table = re.search(r'id="reservation-status"(.*?)</table>', html, flags=re.S)
        self.assertIsNotNone(table, "「예약 현황」 표(#reservation-status)가 화면에 없다")
        rows = []
        for tr in re.findall(r"<tr>(.*?)</tr>", table.group(1), flags=re.S):
            cols = {name: " ".join(re.sub(r"<[^>]+>", "", value).split()) for name, value in re.findall(r'data-col="(\w+)"[^>]*>(.*?)</td>', tr, flags=re.S)}
            if cols:
                rows.append((cols["date"], cols["store"], cols["product"], cols["total"], cols["limit"], cols["state"]))
        return rows

    # 기능: 예약 화면 · 예약 완료 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도 초과를 보여 준다 (ST) · F-PICKUP-010 · T-PICKUP-010-FUNC-001
    def test_st_total_limit_and_over_limit_per_date_store_product(self):
        store = "본점 (08:00~20:00, 월요일 휴무)"
        cases = [
            ("5개 + 4개 → 합계 9개 · 한도 12개", [(5, "2026-12-02 11:00"), (4, "2026-12-02 12:00")], [("12-02(수)", store, "호두 깜빠뉴", "9개", "12개", "정상")]),
            ("12개 → 한도 초과 아님", [(12, "2026-12-02 11:00")], [("12-02(수)", store, "호두 깜빠뉴", "12개", "12개", "정상")]),
            ("13개 → 한도 초과", [(13, "2026-12-02 11:00")], [("12-02(수)", store, "호두 깜빠뉴", "13개", "12개", "한도 초과")]),
            (
                "서울 날짜 · 상품별로 나뉜다(08:00 서울 = UTC 전날)",
                [(3, "2026-12-02 08:00"), (2, "2026-12-02 19:30"), (4, "2026-12-03 11:00"), (6, "2026-12-02 11:00", SALT)],
                [
                    ("12-02(수)", store, "호두 깜빠뉴", "5개", "12개", "정상"),
                    ("12-02(수)", store, "소금빵", "6개", "20개", "정상"),
                    ("12-03(목)", store, "호두 깜빠뉴", "4개", "12개", "정상"),
                ],
            ),
        ]
        for label, existing, want in cases:
            with self.subTest(label):
                self.given(existing)  # Given: 이미 저장된 예약
                response = self.client.get(STATUS_PAGE)  # When: 예약 화면을 연다
                got = sorted(self.table(response.content.decode("utf-8")))  # Then: 표의 줄
                self.assertEqual(got, sorted(want), f"{label} → 표 {sorted(want)}이어야 하는데 {got}")
        with self.subTest("예약 0건 → 빈 표 문구"):
            self.given()  # Given: 예약 없음
            html = self.client.get(STATUS_PAGE).content.decode("utf-8")  # When: 예약 화면을 연다
            self.assertIn("아직 예약이 없습니다.", html, "예약이 0건일 때 「아직 예약이 없습니다.」가 보여야 한다")  # Then: 빈 표 문구
        with self.subTest("예약 완료 화면의 표"):
            self.given()  # Given: 예약 없음
            with frozen_now(NOW):  # When: 12-02 11:00 2개를 예약해 예약 완료 화면을 받는다
                response = self.client.post(STATUS_PAGE, {"store": self.store.pk, "product": SLUG, "quantity": 2, "pickup_date": "2026-12-02", "pickup_time": "11:00"})
            got = self.table(response.content.decode("utf-8"))  # Then: 완료 화면 표에 2개 / 12개
            self.assertEqual([(g[0], g[3], g[4]) for g in got], [("12-02(수)", "2개", "12개")], f"예약 완료 화면의 표가 12-02 합계 2개 · 한도 12개여야 하는데 {got}")

    # 기능: 예약 화면 · 예약 완료 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도 초과를 보여 준다 (ST) · F-PICKUP-010 · T-PICKUP-010-INT-001
    def test_st_accepted_reservation_adds_to_table_rejected_does_not(self):
        steps = [
            ("3개 받음 → 표 3개", row("3개", 3, "2026-12-02", "11:00", None), "3개"),
            ("11개 거절 → 표 3개 그대로", row("11개", 11, "2026-12-02", "12:00", MSG_RP5), "3개"),
            ("2개 더 받음 → 표 5개", row("2개", 2, "2026-12-02", "12:00", None), "5개"),
        ]
        self.given()  # Given: 예약이 없는 본점(단계마다 이어서 쌓는다)
        for label, spec, total in steps:
            with self.subTest(label):
                before = saved_counts()
                result = self.book(spec)  # When: 예약 화면에서 예약
                after = saved_counts()  # Then: 받으면 저장이 1건 늘고 거절이면 그대로, 표 합계가 따라간다
                self.assertEqual(result["ok"], spec["want"] is None, f"{label} → 결과 「{result['message']}」")
                self.assertEqual(after["reservations"] - before["reservations"], 1 if spec["want"] is None else 0, f"{label} → 늘어난 예약 {after['reservations'] - before['reservations']}건")
                shown = [r[3] for r in self.table(self.client.get(STATUS_PAGE).content.decode("utf-8"))]
                self.assertEqual(shown, [total], f"{label} → 표 합계 {total}이어야 하는데 {shown}")
