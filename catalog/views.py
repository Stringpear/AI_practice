"""본사 화면: 홈과 상품 목록. 상품 상세·회원 등급·장바구니·주문 화면은 shop_views.py에 있다."""

from decimal import ROUND_HALF_UP, Decimal
from types import SimpleNamespace

from django.db.models import Count, Prefetch, Q, Sum
from django.shortcuts import get_object_or_404, render

from .models import Category, Ingredient, Product, Review, Stock, Store


def category_nav():
    """종류 필터에 보여 줄 종류와 판매 중인 상품 수(쿼리 1번)."""
    return Category.objects.annotate(active_count=Count("products", filter=Q(products__is_active=True))).order_by(
        "display_order"
    )


def home(request):
    context = {
        "product_count": Product.objects.filter(is_active=True).count(),
        "store_count": Store.objects.count(),
        "open_store_count": Store.objects.filter(is_open=True).count(),
        "review_count": Review.objects.count(),
        "categories": category_nav(),
    }
    return render(request, "catalog/home.html", context)


def _ingredient_text(names):
    """재료 이름(가나다순으로 받은 목록)을 3개까지 보이고, 나머지는 '외 N개'로 줄인다. (R3)"""
    if len(names) <= 3:
        return ", ".join(names)
    return f"{', '.join(names[:3])} 외 {len(names) - 3}개"


def _rating_text(total, count):
    """숨김 리뷰를 뺀 별점 합과 리뷰 수로 '평균 (리뷰 수)'를 만든다. 소수 둘째 자리에서 반올림(5 이상 올림). (R5)"""
    if not count:
        return "리뷰 없음"
    average = (Decimal(total) / Decimal(count)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return f"{average} ({count})"


def product_rows(products):
    """목록에 보일 상품마다 값을 한꺼번에 읽어 템플릿이 쓰는 이름으로 묶는다(쿼리 수가 상품 수와 무관하다).

    products: 판매 중 상품의 쿼리셋(정렬 포함). 종류 · 재료 · 재고 합계 · 별점을 상품마다 따로 읽지 않고
    종류는 JOIN, 재료는 한 번에 미리 읽기, 재고와 별점은 상품별 집계 쿼리 한 번씩으로 읽는다.
    """
    rows = list(
        products.select_related("category").prefetch_related(
            Prefetch("ingredients", queryset=Ingredient.objects.order_by("name"))
        )
    )
    # 영업 중인 매장의 재고만 더한다(R4). 별점은 숨김 리뷰를 뺀다(R5). 둘 다 같은 상품 집합(하위 쿼리)으로 한정한다.
    stock_by_product = dict(
        Stock.objects.filter(product__in=products.order_by(), store__is_open=True)
        .values_list("product_id")
        .annotate(total=Sum("quantity"))
    )
    rating_by_product = {
        product_id: (total, count)
        for product_id, total, count in Review.objects.filter(product__in=products.order_by(), is_hidden=False)
        .values_list("product_id")
        .annotate(total=Sum("rating"), count=Count("id"))
    }
    return [
        SimpleNamespace(
            slug=product.slug,
            name=product.name,
            price=product.price,
            category=product.category,
            ingredient_names=_ingredient_text([ingredient.name for ingredient in product.ingredients.all()]),
            stock_total=stock_by_product.get(product.pk) or 0,
            rating_summary=_rating_text(*rating_by_product.get(product.pk, (0, 0))),
        )
        for product in rows
    ]


def product_list(request):
    """본사 상품 목록. ?category=<slug>로 종류를 고른다. 판매 중지 상품은 보여 주지 않는다(R1)."""
    products = Product.objects.filter(is_active=True).order_by("category__display_order", "name")
    selected = None
    slug = request.GET.get("category")
    if slug:
        selected = get_object_or_404(Category, slug=slug)
        products = products.filter(category=selected)
    context = {
        "products": product_rows(products),
        "categories": category_nav(),
        "selected": selected,
    }
    return render(request, "catalog/product_list.html", context)
