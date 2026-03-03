from .cart import Cart

def cart(request):
    """🔥 Счетчик корзины везде"""
    cart = Cart(request)
    return {'cart': cart}
