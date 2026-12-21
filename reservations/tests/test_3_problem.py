"""문제 3 픽업 예약 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고(알려진 버그), 고친 뒤 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-3.md RP1 · RP6, 결정 테이블 E2 · E3 · E8 · E9)으로 계산한 값이다.
지금 화면의 결과(월요일 예약 완료 · 한도를 넘긴 예약 완료)를 정답으로 옮기지 않았다.
테스트 이름의 번호는 harness/CONTRACT-3.md 「재현 테스트」 표의 번호다. 체크리스트 기능 한 줄 × TYPE마다 테스트 하나, 정답 데이터셋 한 줄은 subTest 한 행이다.
"""

from reservations.tests.flow import make_pickup_store
from reservations.tests.test_3_features import MSG_RP2, PickupTestCase, msg_rp6, row

MSG_MONDAY = "선택한 날(월요일)은 본점 휴무일입니다."


class ClosedWeekdayTests(PickupTestCase):
    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_weekday_rejected_other_weekdays_accepted(self):
        self.sunday_closed = make_pickup_store("강남점", opens=8, closes=20, closed_weekday=6)
        self.run_rows(
            [
                row("월요일 12-07 11:00(E2) → 휴무 거절", 2, "2026-12-07", "11:00", MSG_MONDAY),
                row("일요일 12-06 11:00(E3) → 예약 완료", 2, "2026-12-06", "11:00", None),
                row("월요일 07:00(휴무 + 영업시간) → 휴무 안내가 먼저", 2, "2026-12-07", "07:00", MSG_MONDAY),
                row("일요일 휴무 매장: 일요일 12-06 → 거절", 2, "2026-12-06", "11:00", "선택한 날(일요일)은 강남점 휴무일입니다.", store="sunday_closed"),
                row("일요일 휴무 매장: 월요일 12-07 → 예약 완료", 2, "2026-12-07", "11:00", None, store="sunday_closed"),
            ]
        )
        self.assertNotEqual(MSG_MONDAY, MSG_RP2, "휴무 안내와 영업시간 안내는 서로 다른 문구여야 한다")


class DailyTotalTests(PickupTestCase):
    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_daily_limit_counts_all_times_of_the_day(self):
        self.run_rows(
            [
                row("11:00에 10개 있을 때 12:00 3개(E8) → 남은 2개 거절", 3, "2026-12-02", "12:00", msg_rp6(2), existing=[(10, "2026-12-02 11:00")]),
                row("11:00에 10개 있을 때 12:00 2개(E9) → 예약 완료", 2, "2026-12-02", "12:00", None, existing=[(10, "2026-12-02 11:00")]),
                row("11:00 5개 + 13:00 5개 있을 때 12:00 3개 → 합산해 거절", 3, "2026-12-02", "12:00", msg_rp6(2), existing=[(5, "2026-12-02 11:00"), (5, "2026-12-02 13:00")]),
                row("11:00 5개 + 13:00 5개 있을 때 15:00 2개 → 예약 완료", 2, "2026-12-02", "15:00", None, existing=[(5, "2026-12-02 11:00"), (5, "2026-12-02 13:00")]),
                row("서울 08:00(UTC 전날)에 10개 있을 때 같은 날 19:30 3개 → 거절", 3, "2026-12-02", "19:30", msg_rp6(2), existing=[(10, "2026-12-02 08:00")]),
                row("다음 날 서울 08:00(UTC로는 12-02)에 10개 있을 때 12-02 19:30 10개 → 예약 완료", 10, "2026-12-02", "19:30", None, existing=[(10, "2026-12-03 08:00")]),
                row(
                    "다른 날 · 다른 상품은 시각이 달라도 세지 않는다",
                    10,
                    "2026-12-02",
                    "12:00",
                    None,
                    existing=[(10, "2026-12-03 11:00"), (12, "2026-12-02 11:00", "salt-bread")],
                ),
            ]
        )
