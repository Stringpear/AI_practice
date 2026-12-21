"""문제 1 상품 목록 — 회귀 테스트(지킬 기능). 고치기 전과 고친 뒤 모두 통과해야 한다.

맞다고 볼 값은 업무 규칙(docs/rules-1.md, docs/rules-2.md)으로 계산한 값이다. 지금 화면 값을 베끼지 않았다.
테스트 이름의 번호는 harness/CONTRACT-1.md 「지킬 기능」 표의 번호다. 각 테스트 바로 위 주석은 그 표의 기능 이름이다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

LIST = "/products/"
DETAIL_RATING = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
ROW_COUNT = re.compile(r'id="row-count"[^>]*>(.*?)</span>', re.S)


def squash(text):
    return " ".join(text.split())


class ListTestCase(TestCase):
    """종류 둘, 매장 셋(영업 둘 + 휴업 하나)을 미리 만들어 둔 바탕."""

    def setUp(self):
        self.cake = make_category("케이크", "cake", display_order=1)
        self.bread = make_category("식빵", "bread", display_order=2)
        self.open1 = make_store("본점")
        self.open2 = make_store("강남점")
        self.closed = make_store("수원점", is_open=False)

    def rows(self, url=LIST):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 {response.status_code}")
        return read_rows(response.content)

    def row(self, name, url=LIST):
        found = by_name(self.rows(url))
        self.assertIn(name, found, f"「{name}」 줄이 목록에 없다: 보이는 상품 {list(found)}")
        return found[name]

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = DETAIL_RATING.search(html)
        self.assertIsNotNone(found, "상품 상세에 리뷰 머리(별점)가 없다")
        return squash(found.group(1))


class ActiveProductTests(ListTestCase):
    # 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_listed(self):
        active = ["단팥빵", "소금빵", "크림빵", "바게트", "쌀빵"]
        for name in active:
            make_product(name, self.cake)
        make_product("중지빵", self.cake, is_active=False)
        seen = names(self.rows())
        self.assertEqual(sorted(seen), sorted(active), f"판매 중 5개 + 판매 중지 1개 → 보여야 할 줄 5개, 실제 {len(seen)}줄 {seen}")
        self.assertNotIn("중지빵", seen, "판매 중지 상품 「중지빵」이 목록에 보인다")


class OrderTests(ListTestCase):
    # 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_category_order_then_name_order(self):
        # 일부러 종류 순서 · 이름순과 다르게 등록한다. 「가나 식빵」은 이름만 보면 케이크보다 앞이다.
        make_product("우유 식빵", self.bread)
        make_product("호두 롤", self.cake)
        make_product("가나 식빵", self.bread)
        make_product("녹차 롤", self.cake)
        rows = self.rows()
        self.assertEqual(
            names(rows), ["녹차 롤", "호두 롤", "가나 식빵", "우유 식빵"],
            f"케이크(1) 녹차 롤·호두 롤 → 식빵(2) 가나 식빵·우유 식빵 순이어야 한다: 실제 {names(rows)}",
        )
        self.assertEqual([r["category"] for r in rows], ["케이크", "케이크", "식빵", "식빵"])


class IngredientTests(ListTestCase):
    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_three_ingredients_all_shown(self):
        make_product("재료3", self.cake, ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(self.row("재료3")["ingredients"], "밀가루, 버터, 호두", "재료 3개 → 3개 모두, 「외」 없이")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_four_ingredients_cut_to_three_plus_one(self):
        make_product("재료4", self.cake, ingredients=["호두", "버터", "밀가루", "설탕"])
        self.assertEqual(self.row("재료4")["ingredients"], "밀가루, 버터, 설탕 외 1개", "재료 4개 → 가나다순 3개 + 외 1개")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name_not_insertion(self):
        # 넣은 순서(호두, 버터, 밀가루)와 가나다순(밀가루, 버터, 호두)이 다르다
        make_product("순서", self.cake, ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(self.row("순서")["ingredients"], "밀가루, 버터, 호두", "넣은 순서가 아니라 가나다순이어야 한다")

    # 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_five_ingredients_cut_to_three_plus_two(self):
        make_product("재료5", self.cake, ingredients=["호두", "버터", "밀가루", "설탕", "달걀"])
        self.assertEqual(self.row("재료5")["ingredients"], "달걀, 밀가루, 버터 외 2개", "재료 5개 → 가나다순 3개 + 외 2개")


class StockTests(ListTestCase):
    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_open_stores_only(self):
        # 리뷰도 여럿 붙여, 재고와 리뷰를 한 번에 합치다 합이 부풀려지는 실수도 잡는다
        make_product("합계", self.cake, stocks=[(self.open1, 3), (self.open2, 4), (self.closed, 10)], reviews=[4, 5, 5])
        self.assertEqual(self.row("합계")["stock"], "7개", "본점 3 + 강남점 4 + 수원점(휴업) 10 → 영업 매장만 더한 7개")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_only_is_soldout(self):
        make_product("휴업만", self.cake, stocks=[(self.closed, 5)])
        make_product("영업0휴업5", self.cake, stocks=[(self.open1, 0), (self.closed, 5)])
        self.assertEqual(self.row("휴업만")["stock"], "품절", "휴업 매장에만 재고 5개 → 품절")
        self.assertEqual(self.row("영업0휴업5")["stock"], "품절", "영업 매장 0 + 휴업 매장 5 → 품절")

    # 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_soldout_boundary_zero_and_one(self):
        make_product("재고0", self.cake, stocks=[(self.open1, 0)])
        make_product("재고1", self.cake, stocks=[(self.open1, 1)])
        self.assertEqual(self.row("재고0")["stock"], "품절", "영업 매장 재고 0개 → 품절")
        self.assertEqual(self.row("재고1")["stock"], "1개", "영업 매장 재고 1개 → 1개(품절 아님)")


class RatingTests(ListTestCase):
    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_excludes_hidden_and_rounds_half_up(self):
        make_product("별점", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        self.assertEqual(self.row("별점")["rating"], "4.3 (4)", "보이는 4·4·5·4 + 숨김 1 → 평균 4.25 → 4.3 (4)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_just_below_half_rounds_down(self):
        # 5점 6개 + 4점 19개 = 106 ÷ 25 = 4.24 → 4.2 (4.25와 한 칸 차이)
        make_product("별점424", self.cake, reviews=[5] * 6 + [4] * 19)
        self.assertEqual(self.row("별점424")["rating"], "4.2 (25)", "리뷰 25개 평균 4.24 → 4.2 (25)")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_no_visible_review_is_no_review_text(self):
        make_product("리뷰0", self.cake)
        make_product("숨김만", self.cake, reviews=[(1, True)])
        self.assertEqual(self.row("리뷰0")["rating"], "리뷰 없음", "리뷰 0개 → 리뷰 없음")
        self.assertEqual(self.row("숨김만")["rating"], "리뷰 없음", "보이는 리뷰 없음(숨김 1개뿐) → 리뷰 없음")

    # 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_single_review_shows_one_decimal(self):
        make_product("리뷰1", self.cake, reviews=[5])
        self.assertEqual(self.row("리뷰1")["rating"], "5.0 (1)", "리뷰 1개(5점) → 5.0 (1)")


class DetailRatingTests(ListTestCase):
    # 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_same_as_list(self):
        reviewed = make_product("상세별점", self.cake, reviews=[4, 4, 5, 4, (1, True)])
        empty = make_product("상세없음", self.cake)
        self.assertEqual(self.row("상세별점")["rating"], "4.3 (4)", "목록: 4.25 → 4.3 (4)")
        self.assertEqual(self.detail_rating(reviewed), "4.3 (4)", "상세도 목록과 같은 4.3 (4)")
        self.assertEqual(self.row("상세없음")["rating"], "리뷰 없음")
        self.assertEqual(self.detail_rating(empty), "리뷰 없음", "리뷰가 없으면 상세도 리뷰 없음")


class LinkTests(ListTestCase):
    # 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        make_product("호두 롤", self.cake, slug="cake-001")
        row = self.row("호두 롤")
        self.assertEqual(row["href"], "/products/cake-001/", "slug cake-001 → /products/cake-001/")
        detail = self.client.get(row["href"])
        self.assertEqual(detail.status_code, 200, f"상세 응답 {detail.status_code}")
        self.assertContains(detail, "호두 롤")


class FreshnessTests(ListTestCase):
    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_shows_next_request(self):
        product = make_product("재고변경", self.cake, stocks=[(self.open1, 3), (self.open2, 4)])
        self.assertEqual(self.row("재고변경")["stock"], "7개", "처음: 3 + 4 → 7개")
        Stock.objects.filter(product=product, store=self.open1).update(quantity=8)
        self.assertEqual(self.row("재고변경")["stock"], "12개", "본점 3 → 8로 바꾼 뒤 새로 고침 → 8 + 4 = 12개")

    # 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_shows_next_request(self):
        product = make_product("리뷰변경", self.cake, reviews=[4])
        self.assertEqual(self.row("리뷰변경")["rating"], "4.0 (1)", "처음: 4점 1개 → 4.0 (1)")
        review = Review.objects.create(product=product, rating=5)
        self.assertEqual(self.row("리뷰변경")["rating"], "4.5 (2)", "5점 리뷰를 더한 뒤 → 4.5 (2)")
        Review.objects.filter(pk=review.pk).update(is_hidden=True)
        self.assertEqual(self.row("리뷰변경")["rating"], "4.0 (1)", "그 리뷰를 숨긴 뒤 → 4.0 (1)")


class CategoryFilterTests(ListTestCase):
    # 종류를 골라 그 종류 상품만 보인다
    def test_c1_category_filter_shows_only_that_category(self):
        make_product("케이크A", self.cake)
        make_product("케이크B", self.cake)
        make_product("케이크중지", self.cake, is_active=False)
        make_product("식빵A", self.bread)
        response = self.client.get("/products/?category=cake")
        self.assertEqual(names(read_rows(response.content)), ["케이크A", "케이크B"], "케이크만, 판매 중지 제외")
        self.assertEqual(names(self.rows("/products/?category=bread")), ["식빵A"], "식빵만")
        self.assertContains(response, "케이크 (2)")  # 종류 칩의 판매 중 상품 수
        self.assertEqual(self.client.get("/products/?category=nothing").status_code, 404, "없는 종류 → 404")


class PriceColumnTests(ListTestCase):
    # 목록 표의 정가와 골드 회원가 칸
    def test_c2_price_and_gold_member_price_columns(self):
        make_product("가격A", self.cake, price=4350)
        make_product("가격B", self.cake, price=5000)
        make_product("가격C", self.cake, price=2990)
        basic = by_name(self.rows())
        self.assertEqual(basic["가격A"]["price"], "4,350원", "정가 4,350원")
        self.assertNotIn("member_price", basic["가격A"], "일반 등급에는 회원가 칸이 없다")
        self.client.post("/member/tier/", {"tier": "gold", "next": "/"})
        gold = by_name(self.rows())
        self.assertEqual(gold["가격A"]["price"], "4,350원", "골드여도 정가 칸은 정가")
        # 규칙 P2: 정가 × 90 ÷ 100, 10원 미만 버림
        self.assertEqual(gold["가격A"]["member_price"], "3,910원", "4,350 → 3,915 → 3,910원")
        self.assertEqual(gold["가격B"]["member_price"], "4,500원", "5,000 → 4,500원")
        self.assertEqual(gold["가격C"]["member_price"], "2,690원", "2,990 → 2,691 → 2,690원")


class CountTextTests(ListTestCase):
    # 목록 맨 위의 「N개」 건수와 상품이 없을 때 문구
    def test_c3_row_count_and_empty_message(self):
        for name in ["하나", "둘", "셋"]:
            make_product(name, self.cake)
        make_product("중지", self.cake, is_active=False)
        html = self.client.get(LIST).content.decode("utf-8")
        self.assertEqual(squash(ROW_COUNT.search(html).group(1)), "3개", "판매 중 3개 + 중지 1개 → 맨 위 3개")

    # 목록 맨 위의 「N개」 건수와 상품이 없을 때 문구
    def test_c3_empty_list_message(self):
        html = self.client.get(LIST).content.decode("utf-8")
        self.assertEqual(squash(ROW_COUNT.search(html).group(1)), "0개")
        self.assertIn("판매 중인 상품이 없습니다.", html, "상품이 없을 때 문구")
