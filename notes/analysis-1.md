# 문제 1 상품 목록 — 원인 분석 (코드는 고치지 않았다)

근거: `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「재현」 표(`harness/results/1/measure-repro.json`) · 직접 연 코드.

## 1. 요청이 지나가는 길

| 단계 | 위치 | 하는 일 |
|---|---|---|
| 주소 | `catalog/urls.py:9` `products/` | `views.product_list`로 보낸다 |
| 뷰 | `catalog/views.py:27-40` | `Product.objects.filter(is_active=True).order_by(...)`(+ `?category=`면 `get_object_or_404(Category)`와 `filter`). `select_related` · `prefetch_related` · 집계가 없는 **지연 쿼리셋**을 `products`로 넘긴다. `category_nav()`(쿼리 1번)도 넘긴다 |
| 템플릿 | `templates/catalog/product_list.html:17-28` | 상품 한 줄마다 `product.category.name` · `product.ingredient_names` · `product.stock_total` · `product.rating_summary`(두 번)를 부른다 |
| 모델 | `catalog/models.py:51-72` | `ingredient_names`는 `self.ingredients.order_by("name")`, `stock_total`은 `self.stocks.filter(...).aggregate(...)`, `rating_summary`는 `self.reviews.filter(...).aggregate(...)`를 **부를 때마다 새 쿼리**로 연다 |

## 2. 왜 느린가 — 상품 1개마다 쿼리 5개 (N+1)

상품 한 줄을 그릴 때 나가는 쿼리:

| # | 템플릿 줄 | 원인 코드 | 쿼리 |
|---|---|---|---|
| 1 | `product_list.html:20` `product.category.name` | 뷰에 `select_related("category")`가 없어 상품마다 종류를 따로 읽는다 | 1 |
| 2 | `:23` `product.ingredient_names` | `models.py:54` `ingredients.order_by("name")` — 정렬을 붙이면 prefetch 결과도 못 쓰고 상품마다 쿼리 | 1 |
| 3 | `:24` `product.stock_total` | `models.py:62` 상품마다 재고 합계 쿼리 | 1 |
| 4 | `:27` `product.rating_summary == '리뷰 없음'` | `models.py:68` 상품마다 리뷰 집계 | 1 |
| 5 | `:27` `{{ product.rating_summary }}` | 같은 프로퍼티를 한 번 더 불러 같은 쿼리를 **다시** 보낸다(캐시 없음) | 1 |

`products|length`(`:5`)는 쿼리셋을 한 번 채워 두므로 `for`는 같은 결과를 쓴다(추가 쿼리 없음). 회원가 칸은 `member_price` 필터가 계산만 해서 쿼리가 없다. 세션은 `signed_cookies`(`bakery/settings.py:31`)라 DB를 읽지 않는다.

고정 쿼리: 상품 목록 1 + `category_nav()` 1 = 2, 종류를 고르면 `get_object_or_404` 1이 더해져 3.

**계산한 쿼리 수 = 5 × 상품 수 + 고정(2 또는 3) vs 잰 값**

| 화면 | 상품 수 | 계산 | 잰 쿼리 수 | 같나 |
|---|---|---|---|---|
| 케이크 `?category=cake` | 20 | 5×20 + 3 = 103 | 103 | 같다 |
| 식빵·하드빵 `?category=bread` | 120 | 5×120 + 3 = 603 | 603 | 같다 |
| 전체 | 600 | 5×600 + 2 = 3,002 | 3,002 | 같다 |

세 값이 모두 맞으므로 원인으로 본다. 시간도 상품 수에 비례해 늘었다(41.8 → 240.0 → 1,198.2ms).

## 3. 어떻게 고칠까 — 두 방법 비교

화면 값은 R1~R7 그대로, 제약 1(페이지 나누기 금지) · 제약 2(화면 결과 저장 금지)를 지킨다. 둘 다 요청마다 새로 읽으므로 R7을 지킨다.

| | 방법 A: 뷰에서 한꺼번에 읽어 줄 데이터를 만든다 | 방법 B: 쿼리셋에 prefetch · 집계를 붙이고 모델 프로퍼티가 그 값을 쓴다 |
|---|---|---|
| 내용 | `product_list` 뷰가 `select_related("category")`로 상품을 읽고, 재료(`prefetch_related`) · 영업 매장 재고 합계(상품별 `GROUP BY` 1번) · 보이는 리뷰 합과 수(1번)를 따로 모아 상품마다 `name · slug · price · category · ingredient_names · stock_total · rating_summary`를 가진 행 객체로 템플릿에 넘긴다 | 뷰에서 `prefetch_related` · `annotate`를 붙이고, `Product.ingredient_names` · `stock_total` · `rating_summary`가 미리 읽은 값이 있으면 그것을, 없으면 지금처럼 쿼리를 쓰도록 바꾼다 |
| 바꾸는 파일 | **1개**: `catalog/views.py` | **2개**: `catalog/views.py` · `catalog/models.py` |
| 쿼리 수 | 5개(종류 선택 시 6개) — 상품 수와 무관 | 비슷하게 5~6개 |
| 화면에 보이는 값 | 템플릿 · 모델이 그대로라 같다. 단 R3 · R4 · R5(반올림 `ROUND_HALF_UP`) 계산을 뷰에도 한 번 더 쓰게 된다 | 계산이 모델 한 곳에 남는다 |
| 영향 | 목록 화면만 | 모델 프로퍼티를 쓰는 **상품 상세**(`product_detail.html:21` `rating_summary`)까지 함께 영향 |
| 위험 | 규칙(R3~R5)이 뷰와 모델 두 곳에 있어 한쪽만 고치면 목록과 상세가 어긋날 수 있다 | `annotate` 이름이 프로퍼티와 겹치면 오류가 나서 이름을 따로 써야 한다. 상세 화면 값이 바뀌지 않는지 함께 지켜야 한다 |

**추천: 방법 A** — 화면에 보이는 값은 템플릿과 모델을 그대로 둬 같게 지키고, 바꾸는 파일이 1개(`catalog/views.py`)로 가장 적다. 상세 화면은 영향을 받지 않는다. 대신 R5 반올림 같은 계산이 뷰에 한 번 더 생기므로, 테스트가 R3 · R4 · R5 경계값을 꼭 지켜야 한다(「추측」: 뷰에 계산을 복제하는 것을 팀이 허용하는지는 사람이 정한다).

## 3-1. 바꿀 파일이 왜 `catalog/views.py`인가 — 쓰는 곳 검색 결과

앱 전체(`.venv` · `notes` 제외)에서 후보 코드를 검색한 결과다.

| 검색어 | 찾은 곳 (파일:줄) | 알 수 있는 것 |
|---|---|---|
| `product_list` (뷰 · 주소 이름) | 정의 `catalog/views.py:27` · 연결 `catalog/urls.py:9` · 렌더 `catalog/views.py:40` | 뷰를 부르는 곳은 주소 한 곳뿐이고, 템플릿 `catalog/product_list.html`을 쓰는 코드도 이 뷰 한 곳뿐이다 |
| `{% url 'catalog:product_list' %}` | `base.html:54` · `home.html:11,13` · `order_complete.html:20` · `product_detail.html:5` · `product_list.html:7,9` | 다른 화면은 이 목록으로 **링크만** 건다. 주소 · 이름을 바꾸지 않으면 영향이 없다 |
| `ingredient_names` | 정의 `models.py:52` · 사용 `product_list.html:23` | 목록만 쓴다 |
| `stock_total` | 정의 `models.py:60` · 사용 `product_list.html:24` | 목록만 쓴다 |
| `rating_summary` | 정의 `models.py:66` · 사용 `product_list.html:27`(두 번) · **`product_detail.html:21`** | **상품 상세도 쓴다** |
| `category_nav` | 정의 `views.py:9` · 사용 `views.py:22`(홈) · `views.py:37`(목록) | 홈과 목록이 함께 쓴다 |
| `.ingredients` · `.stocks` · `.reviews` | `shop_views.py:24-26`(상세 화면이 자기 쿼리로 직접 읽음) · `seeding.py` · `tests/factories.py` | 상세는 모델 프로퍼티가 아니라 자기 쿼리를 쓴다(별점만 예외) |

이 검색 결과로 두 방법을 가른다.

- **쿼리가 나가기 시작하는 곳**은 템플릿이 프로퍼티를 부르는 줄(`product_list.html:20,23,24,27`)이고, 거기에 상품을 넘기는 곳은 `views.py:29` 한 곳이다. 그 쿼리셋을 만드는 뷰는 목록 화면 하나에서만 쓴다.
- 방법 A는 이 뷰만 바꾼다. 뷰를 쓰는 곳이 목록 한 곳이라, 바뀌는 화면도 목록 하나다.
- 방법 B는 `models.py`의 프로퍼티를 바꾼다. `rating_summary`는 상품 상세(`product_detail.html:21`)도 쓰므로 **상세 화면까지 영향**이 가고, 그래서 파일이 늘 뿐 아니라 지켜야 할 화면도 늘어난다.
- 템플릿(`product_list.html`)만 바꿔서는 고칠 수 없다. 쿼리는 모델 프로퍼티가 연다(`models.py:54,62,68`). 템플릿에서 프로퍼티 대신 값을 읽으려면 뷰가 그 값을 넘겨야 한다.

그래서 수정 파일은 `catalog/views.py` 하나이고, 나머지는 위 검색 결과의 이유로 건드리지 않는다.

| 건드리지 않을 파일 | 이유 (검색 근거) |
|---|---|
| `catalog/models.py` | `rating_summary`를 상품 상세가 쓴다(`product_detail.html:21`). 바꾸면 상세까지 영향 |
| `templates/catalog/product_list.html` | 뷰가 같은 이름(`name` · `slug` · `price` · `category` · `ingredient_names` · `stock_total` · `rating_summary`)을 넘기면 고칠 필요가 없다 |
| `catalog/shop_views.py` | `product_list`를 쓰지 않는다(검색에 안 나옴). 상세 · 장바구니 · 주문 코드 |
| `catalog/templatetags/member.py` · `context_processors.py` | 쿼리를 열지 않는다(계산 · 세션 읽기만). 회원가는 요청 2의 몫 |
| `catalog/seeding.py` · `bakery/diagnostics.py` | 고치지 않는 파일(CLAUDE.md 「폴더」) |

## 4. 고치면 어디까지 영향이 가나

| 바꿀 코드 | 함께 영향받는 화면 · 기능 | 근거 |
|---|---|---|
| `catalog/views.py:product_list` | 상품 목록 `/products/` · `?category=<slug>` 전체. 판매 중 상품만 보이기(R1), 종류 → 상품명 순서(R2), 주요 재료(R3), 재고 · 품절(R4), 별점 · 리뷰 수(R5), 상품명 링크(R6), 재고 · 리뷰 변경 반영(R7) | `product_list.html:17-28`, `views.py:29-39` |
| 같은 목록 표의 다른 칸 | 정가 · 회원가 칸(`price`가 행 객체에 있어야 한다 — 회원가는 요청 2 몫이라 값은 건드리지 않는다), 맨 위 「N개」, 빈 목록 문구, 종류 필터의 선택 표시 | `product_list.html:5,14,22,30,9` |
| `category_nav()` | 바꾸지 않는다. 홈(`views.py:22`)과 목록이 함께 쓴다 | `views.py:9-13,22,37` |
| 상품 상세 · 장바구니 · 주문 · 픽업 예약 | 방법 A에서는 영향 없음(`models.py` · 템플릿을 바꾸지 않는다) | `shop_views.py`가 `product_list` 코드를 쓰지 않는다 |

## 5. 정리

- 수정 파일: `catalog/views.py`
- 건드리지 않을 파일: `catalog/models.py` · `templates/catalog/product_list.html` · `catalog/shop_views.py` · `catalog/templatetags/*` · `catalog/context_processors.py` · `catalog/seeding.py` · `bakery/diagnostics.py`
- 지킬 기능 후보: R1~R7 + 종류 필터 · 회원가 칸이 그대로 보이는 것 · 「N개」 건수 · 빈 목록 문구
- `notes/keep-1.md`에는 아직 예시 한 줄뿐이다 — 위 기능 후보를 적어야 테스트로 지킬 수 있다.
