"""회원 등급별 할인율과 회원가 계산(업무 규칙 P1 · P2). 화면 코드는 이 모듈만 거친다.

할인율은 운영 설정 `MEMBER_DISCOUNT_RATES`(bakery/settings.py)에서만 읽는다. 끝자리 처리(10원 미만 버림)도 여기에만 적는다.
"""

from django.conf import settings


def discount_rate(tier):
    """등급의 할인율(%). 설정에 없는 등급은 할인이 없다."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


def unit_price(price, tier):
    """정가와 등급으로 화면에 보일 단가(원). 할인이 없는 등급은 정가 그대로다(P1).

    할인이 있으면 정가 × (100 − 할인율) ÷ 100에서 10원 미만을 버린다(P2).
    """
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
