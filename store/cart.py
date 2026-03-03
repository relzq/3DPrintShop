from django.conf import settings
from .models import Product
from django.shortcuts import get_object_or_404

class Cart:
    def __init__(self, request):
        self.session = request.session
        self.cart = self.session.get('cart', {})
    
    def add(self, product, quantity=1, update_quantity=False):
        """Добавить товар С РЕАЛЬНЫМИ ДАННЫМИ"""
        product_id = str(product.id)
        
    
        current_product = get_object_or_404(Product, id=product.id)
        
        if product_id not in self.cart:
            self.cart[product_id] = {
                'name': str(current_product),
                'price': float(current_product.price),
                'quantity': quantity,
                'image': current_product.images.first().image.url if current_product.images.first() else '',
                'product_id': current_product.id,
                'article': getattr(current_product, 'article', 'N/A'),
                'category': str(getattr(current_product.category, 'name', 'Без категории'))
            }
        else:
            if update_quantity:
                self.cart[product_id]['quantity'] = quantity
            else:
                self.cart[product_id]['quantity'] += quantity
        
        self.save()
    
    def save(self):
        self.session['cart'] = self.cart
        self.session.modified = True
    
    def remove(self, product):
        """Удалить товар"""
        product_id = str(product.id)
        if product_id in self.cart:
            del self.cart[product_id]
            self.save()
    
    def clear(self):
        """Очистить корзину"""
        self.session['cart'] = {}
        self.session.modified = True
    
    def get_total_price(self):
        """Общая сумма"""
        total = 0
        for item in self.cart.values():
            price = item.get('price', 0)
            quantity = item.get('quantity', 0)
            total += price * quantity
        return total
    
    def __iter__(self):
        """🔥 Итерация с АКТУАЛЬНЫМИ КАРТИНКАМИ"""
        for item in self.cart.values():
            product = get_object_or_404(Product, id=item.get('product_id', 0))
            item['image'] = product.images.first().image.url if product.images.first() else ''
            item['name'] = str(product)
            item['price'] = float(product.price)
            item['quantity'] = item.get('quantity', 0)
            item['total_price'] = item['price'] * item['quantity']
            item['article'] = getattr(product, 'article', 'N/A')
            item['category'] = str(getattr(product.category, 'name', 'Без категории'))
            yield item
    
    def __len__(self):
        """Количество товаров"""
        total = 0
        for item in self.cart.values():
            total += item.get('quantity', 0)
        return total
    
    def count(self):
        """Общее количество позиций"""
        return len(self.cart)
    
    def get_item(self, product_id):
        """Получить товар по ID"""
        return self.cart.get(str(product_id), None)
