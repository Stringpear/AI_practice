"""회원가 칸과 헤더 배너에 쓰는 템플릿 필터. 계산과 할인율은 catalog/pricing.py에서 가져온다.

    {% load member %}
    {{ product.price|member_price:member_tier|won }}
    {{ member_tier|discount_percent }}
"""

from django import template

from catalog import pricing

register = template.Library()


@register.filter
def member_price(price, tier):
    """정가와 회원 등급으로 목록에 보일 회원가(원)를 돌려준다."""
    return pricing.unit_price(price, tier)


@register.filter
def discount_percent(tier):
    """등급의 할인율(%). 헤더 배너가 실제로 적용하는 할인율을 그대로 보이게 한다(P4)."""
    return pricing.discount_rate(tier)
