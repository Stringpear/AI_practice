"""문제 1 상품 목록 — 재현 테스트. 고치기 전에는 실패하는 것이 맞고, 고친 뒤 통과해야 한다."""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_products

QUERY_LIMIT = 8  # harness/CONTRACT-1.md G1: 상품 수와 무관하게 8개 이하


class QueryCountTests(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200, f"/products/ 응답 {response.status_code}")
        return len(captured.captured_queries)

    # 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        make_products(5)
        few = self.count_queries()
        make_products(20)  # 합쳐서 25개
        many = self.count_queries()
        self.assertEqual(
            many - few, 0,
            f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가)",
        )
        self.assertLessEqual(many, QUERY_LIMIT, f"상품 25개 → 쿼리 {many}개(허용 {QUERY_LIMIT}개 이하)")
