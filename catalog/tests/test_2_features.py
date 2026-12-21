"""문제 2 골드 회원가 — 회귀 테스트(지킬 기능). 고치기 전과 고친 뒤 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호는 harness/CONTRACT-2.md 「지킬 기능」 표의 번호다. 각 테스트 바로 위 주석은 그 표의 기능 이름 · 기능 ID · 테스트 ID다.
기능 한 줄(기능 ID) × TYPE마다 테스트 하나이고, 정답 데이터셋의 한 줄이 subTest 한 행이다(CLAUDE.md 「테스트 표준」).

골드 장바구니 단가를 보는 행은 규칙과 지금 코드가 같은 정가(5,000원 · 2,990원)만 쓴다.
정가 4,350원(3,915 → 3,910원)의 장바구니 단가는 지금 틀리게 나오는 알려진 버그라 재현 테스트 C1이 맡는다.
"""

import re

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pages import read_rows
from catalog.tests.pricing_flow import screen_prices, set_tier

BANNER = re.compile(r'id="member-banner"[^>]*>(.*?)</', re.S)
TOTAL = {"cart": re.compile(r'id="cart-total"[^>]*>(.*?)</', re.S), "order": re.compile(r'id="order-total"[^>]*>(.*?)</', re.S)}


def squash(text):
    return " ".join(re.sub(r"<[^>]+>", "", text).split())


class PricingCase(TestCase):
    def setUp(self):
        self.bread = make_category("식빵·하드빵", "bread")

    def product(self, price):
        return make_product(f"정가 {price:,}원 빵", self.bread, price=price)

    def banner(self, html):
        found = BANNER.search(html)
        return squash(found.group(1)) if found else ""

    def shop(self, tier, items):
        """제공 도구 screen_prices가 한 상품만 따라가므로, 여러 상품의 줄 · 합계를 읽는 얇은 도우미(장바구니 → 주문)."""
        set_tier(self.client, tier)
        self.client.post("/cart/clear/")
        for product, quantity in items:
            self.client.post(f"/cart/add/{product.slug}/", {"quantity": quantity})
        cart = self.client.get("/cart/").content.decode("utf-8")
        order = self.client.post("/order/", follow=True).content.decode("utf-8")
        rows = lambda html, attr: {r["slug"]: r["line_total"] for r in read_rows(html.replace(f"<tr {attr}=", "<tr data-product="))}
        return {
            "cart": (rows(cart, "data-line"), squash(TOTAL["cart"].search(cart).group(1))),
            "order": (rows(order, "data-line"), squash(TOTAL["order"].search(order).group(1))),
        }


class BasicListPriceTests(PricingCase):
    # 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_sees_list_price_on_every_screen(self):
        for name, gold_first in [("일반 등급 처음부터", False), ("골드 뒤 일반으로 되돌림", True)]:
            with self.subTest(경우=name):
                product = self.product(4350)  # Given: 정가 4,350원 상품
                if gold_first:
                    gold = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When: 골드로 한 번 따라간 뒤
                    self.assertEqual(gold["detail"], "3,910원", f"골드 상세 기대 3,910원, 실제 {gold['detail']}")  # Then: 골드는 회원가
                seen = screen_prices(self.client, product.slug, quantity=2, tier="basic")  # When: 일반 등급으로 2개 주문
                for screen in ("list", "detail", "cart_unit", "order_unit"):  # Then: 모든 화면에 정가
                    self.assertEqual(seen[screen], "4,350원", f"{screen} 화면 기대 4,350원, 실제 {seen[screen]}")
                self.assertEqual(seen["cart_line"], "8,700원", f"4,350원 × 2개 줄 금액 기대 8,700원, 실제 {seen['cart_line']}")
                self.assertEqual(seen["order_total"], "8,700원", f"주문 금액 기대 8,700원, 실제 {seen['order_total']}")


class GoldPriceTests(PricingCase):
    # 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_ten_won(self):
        # (정가, 회원가, 확인할 화면). 4,350원의 장바구니 단가는 C1이 맡는다.
        rows = [
            (4350, "3,910원", ("list", "detail", "order_unit")),  # 3,915 → 일의 자리 5 버림(반올림이면 3,920원)
            (2990, "2,690원", ("list", "detail", "cart_unit", "order_unit")),  # 2,691 → 일의 자리 1 버림
            (5000, "4,500원", ("list", "detail", "cart_unit", "order_unit")),  # 버릴 끝자리 없음
        ]
        for price, shown, screens in rows:
            with self.subTest(정가=price):
                product = self.product(price)  # Given: 정가 price원 상품
                seen = screen_prices(self.client, product.slug, quantity=2, tier="gold")  # When: 골드로 2개 주문
                for screen in screens:  # Then: 화면마다 같은 회원가
                    self.assertEqual(seen[screen], shown, f"정가 {price:,}원 → {screen} 화면 기대 {shown}, 실제 {seen[screen]}")
                if price == 4350:
                    self.assertEqual(seen["order_total"], "7,820원", f"3,910원 × 2개 주문 금액 기대 7,820원, 실제 {seen['order_total']}")


class LineAndTotalTests(PricingCase):
    # 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_is_unit_times_quantity_and_total_is_sum(self):
        # (등급, [(정가, 수량, 줄 금액)], 합계)
        rows = [
            ("gold", [(5000, 1, "4,500원"), (2990, 3, "8,070원")], "12,570원"),  # 4,500 × 1 · 2,690 × 3
            ("basic", [(4350, 2, "8,700원"), (5000, 1, "5,000원")], "13,700원"),
        ]
        for tier, lines, total in rows:
            with self.subTest(등급=tier):
                made = [(self.product(price), quantity, line) for price, quantity, line in lines]  # Given: 상품과 수량
                seen = self.shop(tier, [(product, quantity) for product, quantity, _ in made])  # When: 담고 주문
                for place in ("cart", "order"):  # Then: 장바구니 · 주문 완료의 줄 금액과 합계
                    line_rows, shown_total = seen[place]
                    for product, quantity, line in made:
                        self.assertEqual(line_rows[product.slug], line, f"{tier} {place} 정가 {product.price:,}원 × {quantity}개 줄 금액 기대 {line}, 실제 {line_rows[product.slug]}")
                    self.assertEqual(shown_total, total, f"{tier} {place} 합계 기대 {total}, 실제 {shown_total}")


class BannerTests(PricingCase):
    # 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_rate_equals_applied_rate(self):
        for tier, text in [("gold", "골드 회원 10% 할인"), ("basic", "")]:
            with self.subTest(등급=tier):
                product = self.product(5000)  # Given: 정가 5,000원 상품, 설정 할인율 10%
                applied = screen_prices(self.client, product.slug, quantity=1, tier=tier)["detail"]  # When: 그 등급으로 주문까지 따라간 뒤
                self.client.post(f"/cart/add/{product.slug}/")
                pages = {"목록": self.client.get("/products/"), "상세": self.client.get(f"/products/{product.slug}/"), "장바구니": self.client.get("/cart/")}
                pages["주문 완료"] = self.client.post("/order/", follow=True)  # 각 화면의 머리글을 연다
                for screen, response in pages.items():  # Then: 배너 문구와 실제 적용 금액
                    shown = self.banner(response.content.decode("utf-8"))
                    self.assertEqual(shown, text, f"{tier} {screen} 화면 배너 기대 「{text}」, 실제 「{shown}」")
                    if text:
                        rate = int(re.search(r"(\d+)%", shown).group(1))
                        expected = f"{5000 * (100 - rate) // 100:,}원"
                        self.assertEqual(applied, expected, f"배너 {rate}%로 계산한 5,000원 회원가 기대 {expected}, 실제 적용 {applied}")
