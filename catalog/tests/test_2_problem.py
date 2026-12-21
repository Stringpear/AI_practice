"""문제 2 골드 회원 금액이 화면마다 다르다 — 재현 테스트. 고치기 전에는 실패가 정상이고, 고친 뒤 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호는 harness/CONTRACT-2.md 「재현 테스트」 표의 번호다. 각 테스트 바로 위 주석은 그 표의 기능 이름 · 기능 ID · 테스트 ID다.
기능 한 줄(기능 ID)마다 테스트 하나이고, 확인할 값 한 줄이 subTest 한 행이다(CLAUDE.md 「테스트 표준」).
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report


class ProblemCase(TestCase):
    def setUp(self):
        self.bread = make_category("식빵·하드빵", "bread")

    def gold_screens(self):
        product = make_product("호두 깜빠뉴", self.bread, price=4350)  # 정가 4,350원, 골드 2개
        return screen_prices(self.client, product.slug, quantity=2, tier="gold")


class CartSamePriceTests(ProblemCase):
    # 장바구니 단가도 상세 화면의 회원가와 같다 (C1) · F-PRICING-005 · T-PRICING-005-REG-001
    def test_c1_cart_matches_detail_and_order(self):
        # 규칙: 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원, 3,910 × 2개 = 7,820원
        seen = self.gold_screens()  # Given · When: 골드, 4,350원 상품 2개를 담아 주문
        rows = [("장바구니 단가 = 상세 회원가", "cart_unit", "3,910원", "detail"), ("장바구니 합계 = 주문 금액", "cart_total", "7,820원", "order_total")]
        for name, cart_key, shown, other_key in rows:
            with self.subTest(확인=name):
                self.assertEqual(seen[other_key], shown, f"{other_key} 기대 {shown}, 실제 {seen[other_key]}")  # Then: 상세 · 주문은 규칙 값
                self.assertEqual(seen[cart_key], seen[other_key], f"장바구니 {cart_key} {seen[cart_key]}가 {other_key} {seen[other_key]}와 다르다(기대 {shown})")


class SettingFollowTests(ProblemCase):
    # 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1) · F-PRICING-006 · T-PRICING-006-REG-001
    def test_g1_all_five_screens_follow_rate_setting(self):
        # 규칙(할인율 15%): 4,350 × 85 ÷ 100 = 3,697.5 → 3,690원, 배너 「골드 회원 15% 할인」
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 설정만 15%로
            report = follow_report(self.gold_screens())  # When: 골드로 주문까지 따라간다
        for screen, (follows, value) in report.items():  # Then: 화면마다 따라가는가
            with self.subTest(화면=screen):
                self.assertTrue(follows, f"{screen} 화면이 15%를 따르지 않는다: 「{value}」 — {describe_follow(report)}")


class SettingOnlyOnceTests(ProblemCase):
    # 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2) · F-PRICING-007 · T-PRICING-007-REG-001
    def test_g2_rate_read_from_setting_once_and_no_hardcoded_numbers(self):
        found = source_report()  # Given · When: 화면 코드(뷰 · 템플릿)를 읽는다
        with self.subTest(확인="설정 참조 1곳"):  # Then
            self.assertEqual(len(found["setting_reads"]), 1, f"할인율 설정 참조 기대 1곳, 실제 {len(found['setting_reads'])}곳: {found['setting_reads']}")
        with self.subTest(확인="하드코딩 0곳"):
            self.assertEqual(found["literals"], [], f"화면 코드의 할인 숫자 · 문구 기대 0곳, 실제 {len(found['literals'])}곳: {found['literals']}")
