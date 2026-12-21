# 기능 · 코드 · 테스트 매핑

파일을 고쳤을 때 그 영향 범위의 테스트만 먼저 골라 돌리려고 기능 · 코드 · 테스트를 잇는 표다. 선별 규칙과 유지 규칙은 `CLAUDE.md` 「공통 규칙」, ID 규칙은 「이름 규칙」의 「기능 · 테스트 ID」를 따른다.

- 이 파일은 두 담당 서브에이전트가 직접 쓰지 않는다. 담당의 보고를 받아 메인 대화가 한 번에 적는다.
- 문제 1은 테스트까지 채웠다. 문제 2 · 3은 원인 분석(2단계)에서 기능 · 코드 · 검증 기준 번호를 적었고, 테스트 칸은 테스트를 만든 뒤(3단계) 채운다. 코드 칸에는 지금 있는 파일만 적는다 — 수정 때 새로 만들 파일(문제 2의 `catalog/pricing.py` 추천안)은 고친 뒤 더한다.
- ID 번호(NNN)는 DOMAIN 안에서 겹치지 않게 매긴다. 문제 안에서는 「지킬 기능」 표 다음 「재현 테스트」 표 순서다. 문제 2 · 3은 체크리스트의 예시(`F-PRICING-004` 헤더 배너, `F-PICKUP-002` 영업시간)에 맞춰 문제마다 1번부터 매겼고, 그래서 문제 1의 골드 회원가 칸은 `F-PRICING-008`이다. (Claude의 해석)
- 「예약 현황」 표(`F-PICKUP-010`)처럼 검증 기준 표에 번호가 아직 없는 기능은 검증 기준 번호 칸에 「새 기능」이라 적고, 테스트를 만들 때 번호를 정해 고친다.
- 문제 1 테스트는 `baseline-1` 태그로 고정돼 있어 테스트 주석에 ID를 적지 않았다. 이 표의 이름이 기준이다. 문제 2 · 3 테스트는 바로 위 주석 끝에 ID를 적는다.
- 칸 읽는 법
  - 코드: `파일:함수`. 모든 화면이 실행하는 코드에는 「공용」을 붙였다. 아래 「공용 코드」 표에도 모았다.
  - 테스트: `테스트 ID → 테스트 이름`을 `<br>`로 나눠 적는다. 아직 테스트가 없는 기능은 비워 둔다(ID 검사는 빈 칸을 건너뛴다).
  - 검증 기준 번호: `CONTRACT-N 번호`.
- 이 표는 `catalog/tests/ids.py`가 읽는다(`test_2_ids.py` · `test_3_ids.py`). 칸 모양을 바꾸면 거기도 맞춘다.

| 기능 ID | 기능 | 코드(파일:함수) | 테스트(ID → 이름) | 검증 기준 번호 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | T-CATALOG-001-FUNC-001 → test_r1_only_active_products_listed | CONTRACT-1 R1 |
| F-CATALOG-002 | 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | T-CATALOG-002-FUNC-001 → test_r2_category_order_then_name_order | CONTRACT-1 R2 |
| F-CATALOG-003 | 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다 | `catalog/views.py:product_rows`<br>`catalog/views.py:_ingredient_text` | T-CATALOG-003-FUNC-001 → test_r3_three_ingredients_all_shown<br>T-CATALOG-003-FUNC-002 → test_r3_four_ingredients_cut_to_three_plus_one<br>T-CATALOG-003-FUNC-003 → test_r3_ingredients_sorted_by_name_not_insertion<br>T-CATALOG-003-FUNC-004 → test_r3_five_ingredients_cut_to_three_plus_two | CONTRACT-1 R3 |
| F-CATALOG-004 | 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다 | `catalog/views.py:product_rows` | T-CATALOG-004-FUNC-001 → test_r4_stock_open_stores_only<br>T-CATALOG-004-FUNC-002 → test_r4_closed_store_only_is_soldout<br>T-CATALOG-004-FUNC-003 → test_r4_soldout_boundary_zero_and_one | CONTRACT-1 R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다 | `catalog/views.py:product_rows`<br>`catalog/views.py:_rating_text` | T-CATALOG-005-FUNC-001 → test_r5_rating_excludes_hidden_and_rounds_half_up<br>T-CATALOG-005-FUNC-002 → test_r5_rating_just_below_half_rounds_down<br>T-CATALOG-005-FUNC-003 → test_r5_no_visible_review_is_no_review_text<br>T-CATALOG-005-FUNC-004 → test_r5_single_review_shows_one_decimal | CONTRACT-1 R5 |
| F-CATALOG-006 | 상품명을 누르면 그 상품의 상세 화면으로 간다 | `templates/catalog/product_list.html`<br>`catalog/urls.py` | T-CATALOG-006-FUNC-001 → test_r6_name_links_to_detail | CONTRACT-1 R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list`<br>`catalog/views.py:product_rows` | T-CATALOG-007-FUNC-001 → test_r7_stock_change_shows_next_request<br>T-CATALOG-007-FUNC-002 → test_r7_review_change_shows_next_request | CONTRACT-1 R7 |
| F-CATALOG-008 | 상품 상세의 별점도 목록과 같게 보인다 | `catalog/shop_views.py:product_detail`<br>`catalog/models.py:Product.rating_summary`<br>`templates/catalog/product_detail.html` | T-CATALOG-008-FUNC-001 → test_r8_detail_rating_same_as_list | CONTRACT-1 R8 |
| F-CATALOG-009 | 종류를 골라 그 종류 상품만 보인다 | `catalog/views.py:product_list`<br>`catalog/views.py:category_nav` | T-CATALOG-009-FUNC-001 → test_c1_category_filter_shows_only_that_category | CONTRACT-1 C1 |
| F-CATALOG-010 | 목록 맨 위의 「N개」 건수와 상품이 없을 때 문구 | `catalog/views.py:product_list`<br>`templates/catalog/product_list.html` | T-CATALOG-010-FUNC-001 → test_c3_row_count_and_empty_message<br>T-CATALOG-010-FUNC-002 → test_c3_empty_list_message | CONTRACT-1 C3 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 | `catalog/views.py:product_list`<br>`catalog/views.py:product_rows` | T-CATALOG-011-REG-001 → test_g1_query_count_independent_of_product_count | CONTRACT-1 G1 |
| F-PRICING-008 | 목록 표의 정가와 골드 회원가 칸 | `templates/catalog/product_list.html`<br>`catalog/templatetags/member.py:member_price`<br>`catalog/pricing.py:unit_price` (공용)<br>`bakery/settings.py:MEMBER_DISCOUNT_RATES` (공용)<br>`catalog/context_processors.py:member` (공용) | T-PRICING-008-FUNC-001 → test_c2_price_and_gold_member_price_columns | CONTRACT-1 C2 |
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/pricing.py:unit_price` (공용)<br>`templates/catalog/product_list.html`<br>`templates/catalog/product_detail.html`<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-001-FUNC-001 → test_p1_basic_sees_list_price_on_every_screen | CONTRACT-2 P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/templatetags/member.py:member_price`<br>`catalog/pricing.py:unit_price` (공용)<br>`bakery/settings.py:MEMBER_DISCOUNT_RATES` (공용) | T-PRICING-002-FUNC-001 → test_p2_gold_price_floors_to_ten_won | CONTRACT-2 P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 | `catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/pricing.py:unit_price` (공용)<br>`templates/catalog/cart.html`<br>`templates/catalog/order_complete.html` | T-PRICING-003-FUNC-001 → test_p3_line_is_unit_times_quantity_and_total_is_sum | CONTRACT-2 P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 | `templates/partials/header_extra.html` (공용)<br>`catalog/templatetags/member.py:discount_percent`<br>`catalog/pricing.py:discount_rate` (공용)<br>`bakery/settings.py:MEMBER_DISCOUNT_RATES` (공용) | T-PRICING-004-FUNC-001 → test_p4_banner_rate_equals_applied_rate | CONTRACT-2 P4 |
| F-PRICING-005 | 장바구니 단가도 상세 화면의 회원가와 같다 | `catalog/shop_views.py:product_detail`<br>`catalog/shop_views.py:cart_view`<br>`catalog/shop_views.py:order_create`<br>`catalog/pricing.py:unit_price` (공용) | T-PRICING-005-REG-001 → test_c1_cart_matches_detail_and_order | CONTRACT-2 C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 | `catalog/shop_views.py`<br>`catalog/templatetags/member.py`<br>`templates/partials/header_extra.html` (공용)<br>`catalog/pricing.py:unit_price` (공용)<br>`bakery/settings.py:MEMBER_DISCOUNT_RATES` (공용) | T-PRICING-006-REG-001 → test_g1_all_five_screens_follow_rate_setting | CONTRACT-2 G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 | `catalog/shop_views.py`<br>`catalog/templatetags/member.py`<br>`templates/partials/header_extra.html` (공용)<br>`catalog/pricing.py:discount_rate` (공용)<br>`bakery/settings.py:MEMBER_DISCOUNT_RATES` (공용) | T-PRICING-007-REG-001 → test_g2_rate_read_from_setting_once_and_no_hardcoded_numbers | CONTRACT-2 G2 |
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:Reservation`<br>`reservations/models.py:Notification` | T-PICKUP-001-FUNC-001 → test_ok_valid_reservation_saved_with_one_notification | CONTRACT-3 OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-002-FUNC-001 → test_rp2_opening_hours_boundaries | CONTRACT-3 RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-003-FUNC-001 → test_rp3_two_hours_lead_boundaries | CONTRACT-3 RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-004-FUNC-001 → test_rp4_seven_day_boundaries | CONTRACT-3 RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | T-PICKUP-005-FUNC-001 → test_rp5_quantity_boundaries | CONTRACT-3 RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:DailyCapacity` | T-PICKUP-006-FUNC-001 → test_rp6_same_time_limit_boundaries | CONTRACT-3 RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | T-PICKUP-007-FUNC-001 → test_prio_highest_priority_notice_only | CONTRACT-3 PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:PickupSetting` | T-PICKUP-008-REG-001 → test_c1_closed_weekday_rejected_other_weekdays_accepted | CONTRACT-3 C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다 | `reservations/views.py:reservation_new`<br>`reservations/models.py:DailyCapacity` | T-PICKUP-009-REG-001 → test_c2_daily_limit_counts_all_times_of_the_day | CONTRACT-3 C2 |
| F-PICKUP-010 | 예약 화면 · 예약 완료 화면 아래 「예약 현황」 표가 날짜 · 매장 · 상품별 합계와 한도 초과를 보여 준다 | `reservations/status.py:daily_status`<br>`templates/reservations/_status.html` | T-PICKUP-010-FUNC-001 → test_st_total_limit_and_over_limit_per_date_store_product<br>T-PICKUP-010-INT-001 → test_st_accepted_reservation_adds_to_table_rejected_does_not | CONTRACT-3 ST |

## 공용 코드 — 모든 화면이 실행하는 파일

이 파일이 바뀌면 매핑에서 영향 범위를 좁히지 않고 테스트를 전부 돌린다.

| 파일 | 왜 공용인가 |
|---|---|
| `bakery/settings.py` | 모든 요청이 설정을 읽는다(할인율 · 예약 규칙 숫자 포함) |
| `bakery/urls.py` | 모든 요청이 주소를 거친다 |
| `catalog/context_processors.py` | 모든 화면의 템플릿에 회원 등급 · 장바구니 수를 넘긴다 |
| `templates/base.html` | 모든 화면 템플릿이 이어받는다 |
| `templates/partials/header_extra.html` | `base.html`이 모든 화면에 넣는다(회원 등급 선택 · 배너) |
| `catalog/pricing.py` | 회원가 계산 한 곳. 상세 · 장바구니 · 주문 · 목록 필터 · 모든 화면 머리글의 배너(`header_extra.html` → `member.py`)가 부른다. 문제 2 수정으로 새로 생겼다 |
| `templates/partials/nav_extra.html` | `base.html`이 모든 화면에 넣는다(장바구니 · 픽업 예약 링크) |
