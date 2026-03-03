from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, Http404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.db.models import Q
from .models import Product, Category, Order, OrderItem
from .cart import Cart


def index(request):
    featured_products = Product.objects.filter(featured=True)[:6]
    categories = Category.objects.filter(parent__isnull=True)[:8]
    return render(request, 'store/index.html', {
        'featured_products': featured_products,
        'categories': categories
    })


def cart_detail(request):
    cart = Cart(request)
    return render(request, 'store/cart.html', {'cart': cart})


@csrf_exempt
@require_http_methods(["POST"])
def cart_add(request, product_id):
    try:
        product = get_object_or_404(Product, id=product_id)
        cart = Cart(request)
        cart.add(product)
        return JsonResponse({'status': 'success', 'cart_count': cart.__len__()})
    except Exception:
        return JsonResponse({'status': 'error'}, status=400)


@csrf_exempt
@require_http_methods(["POST"])
def cart_remove(request, product_id):
    """ ✅ Полное удаление товара - для кнопки 🗑️ """
    try:
        product = get_object_or_404(Product, id=product_id)
        cart = Cart(request)
        cart.remove(product)
        return JsonResponse({
            'success': True,
            'message': 'Товар удален'
        })
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@csrf_exempt
@require_http_methods(["POST"])
def cart_update(request, product_id, delta):
    """
    ✅ ТОЧНЫЙ +1/-1 - ПРЯМАЯ РАБОТА С СЕССИЕЙ!
    НИКАКИХ ПРОБЛЕМ С Cart.add()!
    """
    print(f"🔍 DEBUG: product_id={product_id}, delta={delta}")
    
    try:
        product = get_object_or_404(Product, id=product_id)
        
        # 🔥 ПРЯМАЯ РАБОТА С СЕССИЕЙ
        session_cart = request.session.get('cart', {})
        pid = str(product_id)
        
        # Текущее количество
        current_qty = session_cart.get(pid, {}).get('quantity', 0)
        delta_value = 1 if delta == '1' else -1
        new_qty = max(0, current_qty + delta_value)
        
        print(f"🔍 DEBUG: {current_qty} + {delta_value} = {new_qty}")
        
        if new_qty == 0:
            # Удаляем товар
            session_cart.pop(pid, None)
        else:
            # Обновляем товар
            session_cart[pid] = {
                'product_id': product_id,
                'name': product.name,
                'price': float(product.price),
                'quantity': new_qty,
                'image': getattr(product, 'image.url' if hasattr(product, 'image') and product.image else '', ''),
                'article': getattr(product, 'article', 'N/A'),
                'category': str(getattr(product.category, 'name', 'Без категории')) if product.category else 'Без категории'
            }
        
        # Сохраняем в сессию
        request.session['cart'] = session_cart
        request.session.modified = True
        
        # Расчеты
        item_total = session_cart.get(pid, {}).get('quantity', 0) * float(product.price)
        cart_items = [item for item in session_cart.values() if item.get('quantity', 0) > 0]
        cart_total = sum(item['quantity'] * item['price'] for item in cart_items)
        
        total_price_formatted = f"{int(item_total):,}".replace(',', ' ') + '₽'
        cart_total_formatted = f"{int(cart_total):,}".replace(',', ' ') + '₽'
        
        print(f"🔍 DEBUG: RESULT qty={new_qty}, item_total={item_total}")
        
        return JsonResponse({
            'success': True,
            'quantity': new_qty,
            'total_price': item_total,
            'total_price_formatted': total_price_formatted,
            'cart_count': len(cart_items),
            'cart_total': cart_total_formatted
        })
        
    except Exception as e:
        print(f"🔍 ERROR: {str(e)}")
        return JsonResponse({
            'success': False, 
            'error': str(e),
            'quantity': 0,
            'total_price': 0,
            'total_price_formatted': '0₽'
        }, status=400)


def cart_clear(request):
    cart = Cart(request)
    cart.clear()
    messages.success(request, '✅ Корзина очищена!')
    return redirect('store:cart')


def catalog(request):
    products = Product.objects.all()
    categories = Category.objects.all()

    category_id = request.GET.get('category')
    price_max = request.GET.get('price_max')
    price_min = request.GET.get('price_min')
    search = request.GET.get('search', '')

    if category_id:
        products = products.filter(category_id=category_id)
    if price_max:
        products = products.filter(price__lte=price_max)
    if price_min:
        products = products.filter(price__gte=price_min)
    if search:
        products = products.filter(
            Q(name__icontains=search) | Q(article__icontains=search)
        )

    sort = request.GET.get('sort', 'new')
    if sort == 'price':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')
    elif sort == 'name':
        products = products.order_by('name')
    else:
        products = products.order_by('-created_at')

    return render(request, 'store/catalog.html', {
        'products': products,
        'categories': categories,
        'filters': {
            'category': category_id,
            'price_min': price_min,
            'price_max': price_max,
            'search': search,
            'sort': sort
        }
    })


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    return render(request, 'store/product_detail.html', {'product': product})


@login_required
def checkout(request):
    cart = Cart(request)
    if cart.__len__() == 0:
        messages.error(request, '❌ Корзина пуста!')
        return redirect('store:cart')

    if request.method == 'POST':
        try:
            order = Order.objects.create(
                client_name=request.POST['client_name'],
                phone=request.POST['phone'],
                email=request.POST['email'],
                city=request.POST['city'],
                total_price=cart.get_total_price(),
                status='new'
            )

            for item in cart:
                product = Product.objects.get(id=item['product_id'])
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=item['quantity'],
                    price=item['price']
                )

            cart.clear()
            messages.success(request, f'✅ Заказ #{order.id} оформлен!')
            return redirect('store:order_success', order_id=order.id)
        except Exception as e:
            messages.error(request, f'❌ Ошибка: {str(e)}')

    return render(request, 'store/checkout.html', {
        'cart': cart,
        'total_price': cart.get_total_price()
    })


@login_required
def order_success(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    return render(request, 'store/order_success.html', {'order': order})


def category_products(request, category_id):
    category = get_object_or_404(Category, id=category_id)
    products = Product.objects.filter(category=category)
    return render(request, 'store/category.html', {
        'products': products,
        'category': category,
        'categories': Category.objects.all()
    })


def search(request):
    query = request.GET.get('q', '')
    products = Product.objects.filter(
        Q(name__icontains=query) |
        Q(article__icontains=query) |
        Q(short_desc__icontains=query)
    )
    return render(request, 'store/search.html', {
        'products': products,
        'query': query,
        'categories': Category.objects.all()
    })


@login_required
def my_orders(request):
    orders = Order.objects.filter(client_email=request.user.email).order_by('-created_at')
    return render(request, 'store/my_orders.html', {'orders': orders})
