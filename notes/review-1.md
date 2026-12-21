# 문제 1 상품 목록 — 코드 리뷰 (review-diff 스킬이 돌려준 결과 그대로)

**결론: 필수 수정 없음 · 참고 1건**

## 확인 결과

| 구분 | 항목 | 결과 | 근거 |
|---|---|---|---|
| 범위 | 바뀐 앱 파일이 「문제 기록」의 수정 파일 안에만 있나 | 통과 | `git status`에서 바뀐 앱 파일은 `catalog/views.py` 하나이고 이 파일이 수정 파일이다. `.claude/skills/` 아래의 새 폴더 둘은 추적되지 않는 상태다. |
| 범위 | 테스트 · 검증 도구 · seed · `bakery/diagnostics.py` · 업무 문서가 그대로인가 | 통과 | `[범위] 통과 — baseline-1 뒤 수정 파일 1개 중 1개 바뀜 · 범위 밖 0개 · 테스트와 검증 도구 그대로` |
| 범위 | 베이스라인 뒤 검증 기준이 「문제 기록」 절 밖에서 바뀌지 않았나 | 통과 | `git diff --stat baseline-1`에 `catalog/views.py`만 나온다. `harness/CONTRACT-1.md`는 바뀌지 않았다. |
| 기능 | 「영향 범위」 표의 기능마다 테스트가 통과하나 | 통과 | `[회귀 테스트] 11개 중 11개 통과`, `[영향 범위] … 그중 테스트가 없는 기능 0개`. R1~R8, C1~C3이 모두 통과로 나왔다. |
| 기능 | 화면 글자가 그대로인가 | 통과 | `[화면] 표 해시 4곳 중 4곳 같음`. 케이크 · 식빵·하드빵 · 전체 · 상세 별점이 모두 같다. |
| 기능 | 제약 사항을 지켰나 | 통과 | 제약 1: 페이지를 나누는 코드가 없고 행 수가 20 · 120 · 600으로 같다. 제약 2: 저장해 두는 코드가 없고 요청마다 `product_rows()`가 읽는다. `catalog/views.py:51-80` |
| 기능 | 테스트 값에 맞춘 분기나 상수가 없나 | 통과 | `catalog/views.py:30-48`의 `_ingredient_text`와 `_rating_text`는 일반 계산이다. 5 이상 올림은 `ROUND_HALF_UP`으로 했다. 영업 매장만 더하는 조건은 `store__is_open=True`다. 숨김 리뷰는 `is_hidden=False`로 뺐다. |
| 기능 | 템플릿이 쓰는 이름을 모두 넘기나 | 통과 | `product_list.html:18-27`이 읽는 `slug` · `name` · `category.name` · `price` · `ingredient_names` · `stock_total` · `rating_summary`가 모두 `SimpleNamespace`에 있다. |
| 요청 | 완료 조건: 상품이 늘어도 목록을 여는 시간이 함께 늘지 않는다 | 충족 | `[재현 테스트] 1개 중 1개 통과 … 쿼리 수 케이크 6 · 식빵·하드빵 6 · 전체 5개`. 쿼리 수가 103 · 603 · 3,002개에서 6 · 6 · 5개로 줄었고, 전체 시간 중앙값은 1,203.4ms에서 92.2ms로 줄었다. |
| 요청 | 완료 조건: 보이는 값과 형식이 R1~R7 그대로다 | 충족 | 회귀 테스트 11개가 모두 통과했고 표 해시 4곳이 같다. |

## 지적

| 구분 | 파일:줄 | 지적 | 고칠 방법 |
|---|---|---|---|
| 필수 수정 | 없음 | 없음 | 없음 |
| 참고 | `.claude/settings.local.json:4` | 수정 허용 규칙 `Edit(/catalog/views.py)`가 아직 남아 있다. 수정이 끝나면 빼기로 한 규칙이다. 이 파일은 git이 무시해서 diff에는 보이지 않는다. | 호출한 쪽이 이 규칙을 지운다. 그 뒤 `.claude/` 변경은 사람이 확인한다. |

- 이 참고는 설정 파일을 직접 읽어서 알았다. 이 설정이 수정 도중의 상태인지 끝난 뒤의 상태인지는 추측이다.
- `--label after` 검사는 한 번 돌렸다. `harness/results/1/`의 측정 파일은 이 검사가 남기는 것이다. 이 파일 말고는 만들거나 고친 파일이 없다.

## 읽을 곳

- `git diff baseline-1 -- catalog/views.py` 전체: 추가한 import(1-9줄), `_ingredient_text` · `_rating_text` · `product_rows`(30-79줄), 뷰의 `"products": product_rows(products)`(91줄 근처)
- `templates/catalog/product_list.html:17-30`
- `harness/CONTRACT-1.md` 「문제 기록」 · 「영향 범위」
- `.claude/settings.local.json`
