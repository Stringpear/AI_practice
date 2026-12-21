# 문제 2 코드 리뷰 (review-diff)

기준점: `baseline-2` 태그. 새 파일 `catalog/pricing.py`는 아직 추적하지 않는 파일이라 직접 열어 읽었다. 명세: `docs/request-2.md` · `docs/rules-2.md`, 승인한 수정 파일: `harness/CONTRACT-2.md` 「문제 기록」.

## 결론

필수 수정 없음 · 참고 2건

## 확인 표

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바꾼 앱 파일이 「문제 기록」의 수정 파일 안에만 있나 | 충족 | `git status`에서 `M catalog/shop_views.py` · `M catalog/templatetags/member.py` · `M templates/partials/header_extra.html` · `?? catalog/pricing.py` 네 개뿐이다. `[범위] 통과 — baseline-2 뒤 수정 파일 4개 중 4개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 범위 | 테스트 · 검증 도구 · seed · `bakery/diagnostics.py` · `bakery/settings.py` · 업무 문서가 그대로인가 | 충족 | `git diff baseline-2 --name-status`에 위 세 파일만 나온다. |
| 기능 | P1 일반 등급 정가 | 통과 | `통과 ★ 일반 등급에는 모든 화면에서 정가가 보인다 (P1 · 테스트 1개)`. 할인이 없으면 `catalog/pricing.py:20-21`이 정가를 그대로 돌려준다. |
| 기능 | P2 골드 회원가 | 통과 | `통과 ★ 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2 · 테스트 1개)`. `pricing.py:22-23`이 `price*(100-rate)//100`에서 10원 미만을 버린다. |
| 기능 | P3 줄 금액 · 합계 | 통과 | `통과 ★ 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3 · 테스트 1개)`. 줄 금액과 합계 식은 `shop_views.py`에서 바뀐 줄이 없다. |
| 기능 | P4 헤더 배너 할인율 | 통과 | `통과 ★ 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4 · 테스트 1개)`. `header_extra.html:11`이 `discount_percent` 필터로 `pricing.discount_rate`를 출력한다. |
| 기능 | 제약 4: 표시 형식과 화면 구성 | 유지 | 템플릿 diff는 배너 숫자 한 곳뿐이다. 표시 형식 필터(`won`)와 다른 템플릿은 건드리지 않았다. |
| 기능 | 테스트 값에 맞춘 분기나 상수 | 없음 | `pricing.py` 전체를 읽었다. 분기는 `if not rate`뿐이고 특정 가격이나 상품에 맞춘 값은 없다. |
| 기능 | 영향 범위 | 테스트 없는 기능 0개 | `[영향 범위] 바꿀 코드 7곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` |
| 요청 | 완료 조건 1: 모든 화면의 금액이 P1~P4와 같다 | 충족 | `통과 장바구니 단가도 상세 화면의 회원가와 같다 (C1 · 테스트 1개) — 장바구니 단가 3,910원 · 상세 회원가 3,910원`. 측정에서 장바구니 3,910원 / 7,820원, 주문 7,820원이다. |
| 요청 | 완료 조건 2: 설정 한 곳만 바꾸면 다섯 화면이 따라간다 | 충족 | `통과 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1 · 테스트 1개) — 설정 반영 화면 5/5` |
| 요청 | 제약 1 · 2: 설정 한 곳, 화면 코드에 숫자 없음 | 충족 | `통과 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2 · 테스트 1개) — 설정 참조 1곳 · 하드코딩 0곳`. `shop_views.py` · `member.py` · `templates/`에 `settings` · `Decimal` · `0.9` · `10%`가 남아 있지 않다. |
| 요청 | 제약 3: 할인율 설정값 | 충족 | `bakery/settings.py`는 diff에 없다. |

요약: `[회귀 테스트] 4개 중 4개 통과`, `[재현 테스트] 3개 중 3개 통과`, `[그 밖의 테스트] test_2_ids.py — 12개 중 12개 통과`.

## 필수 수정 · 참고

| 구분 | 파일:줄 | 지적 | 고칠 방법 | 처리 |
|---|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 | — |
| 참고 1 | `notes/FEATURE_MAP.md:30-36` | 코드 칸에 새 파일 `catalog/pricing.py`가 없다. 지금 상태에서 `pricing.py`가 바뀌면 매핑에서 찾지 못해 전부 돌리는 쪽으로 처리된다. | 메인 대화가 문제 2 기능 행과 「공용 코드」 표에 `catalog/pricing.py`를 적는다. | 처리함 — F-PRICING-001~008의 코드 칸과 「공용 코드」 표에 적었다. |
| 참고 2 | `catalog/pricing.py:11,20-21` | 설정에 없는 등급은 예전의 `KeyError` 대신 할인 없음(정가)으로 처리된다. 할인율이 0인 등급도 정가 그대로라 10원 미만 버림을 거치지 않는다. 지금 등급은 `basic` · `gold` 둘뿐이고 `basic`은 0%라 영향이 없다. | 지금은 고치지 않는다. 등급을 늘릴 때 이 동작이 의도에 맞는지 확인한다. | 두기로 함 |

추측: 두 참고 항목은 코드를 읽어 판단한 것이고 따로 실행해 확인하지 않았다. `after` 측정은 커밋하지 않은 변경이 있는 상태(`baseline-2-dirty`)에서 잰 것이라, 커밋한 뒤 `after`만 다시 재면 기록이 깔끔해진다. 이 알림은 범위나 기능 문제가 아니다.

## 읽은 곳

- `git diff baseline-2`의 `catalog/shop_views.py:1-9`, `12-17`, `60-66`, `79-85`
- `catalog/templatetags/member.py` 전체
- `templates/partials/header_extra.html:11`
- 새 파일 `catalog/pricing.py` 전체
- `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`
- `notes/FEATURE_MAP.md:30-36`

---

# 두 번째 리뷰 (code-review) — baseline-2 와 fixed-2 사이

담당 서브에이전트가 `.claude/skills/code-review/SKILL.md`의 절차(Standards · Spec 두 축)를 직접 따라 본 결과다. 명세: `docs/request-2.md` · `docs/rules-2.md` · `harness/CONTRACT-2.md`, 표준: `CLAUDE.md`. 바뀐 파일 6개(승인한 수정 파일 4개 + `notes/` 2개)를 봤고, 담당은 `check.py 2`만 직접 돌렸다(`check.py all`은 돌리지 않음).

## 결론

필수 수정 없음. Standards · Spec 두 축 모두 통과, 참고만 있다.

## Standards 축

필수 수정: 없음

| 구분 | 파일:줄 | 지적 | 고칠 방법 |
|---|---|---|---|
| 참고 | `catalog/pricing.py:11` | `.get(tier, 0)`은 설정에 없는 등급을 오류 없이 무할인으로 처리한다(이전에는 `KeyError`). 등급은 `set_tier`가 `TIERS`로 걸러 들어오므로 실제 위험은 낮다. (첫 번째 리뷰 참고 2와 같은 지점) | 조치 불필요. 설정 누락을 빨리 드러내려면 `[tier]`로 되돌릴 수 있다. |
| 참고 | `templates/partials/header_extra.html:11` | `{% load member %}`가 파일 중간 한 줄에 붙었다. 동작 · 화면 구성(제약 4)에는 영향이 없다. | 조치 불필요. 스타일을 맞추려면 파일 맨 위로 옮긴다. |
| 참고 | `notes/review-2.md` | 첫 번째 리뷰 메모가 범위 안에 들어 있다. `notes/`는 묻지 않고 쓰는 곳이다. | 조치 불필요. |

확인한 표준 항목: 수정 파일 범위 안, 테스트 값에 맞춘 분기 없음(`if not rate`는 P1 때문에 필요), 계산이 `pricing.py` 한 곳으로 모임(중복 · Shotgun Surgery 징후 없음), 안 쓰게 된 `Decimal` · `settings` import 정리, 매핑에 `pricing.py` 「공용」 반영.

## Spec 축

필수 수정: 없음

| 요구사항 | 결과 | 근거 |
|---|---|---|
| P1 일반 등급은 정가 | 충족 | `unit_price`가 할인율 0이면 정가를 돌려준다. |
| P2 · P3 모든 화면에서 같은 값 | 충족 | 상세 · 장바구니 · 주문 · 목록 필터가 같은 `pricing.unit_price`를 쓴다. |
| P4 배너 할인율은 실제 할인율 | 충족 | `discount_percent`가 `pricing.discount_rate`를 그대로 보인다. |
| 제약 1 · 2 | 충족 | 설정 읽기는 `pricing.py` 한 곳, 하드코딩 0곳(G2). |
| 제약 3 · 4 | 충족 | `bakery/settings.py`는 diff에 없고 표시 형식 · 템플릿 구조는 그대로다. |
| 완료 조건 2 | 충족 | G1 통과(5/5). |

참고: 15%일 때 정가 4,350원은 `4350*85//100 = 3697 → 3,690원`이다(규칙의 용어 절 예시와 같다고 담당이 코드로 확인). 요청 밖 동작 추가는 없다. 추측은 없다고 담당이 밝혔다.
