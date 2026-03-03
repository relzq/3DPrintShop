from django.contrib import admin
from django.utils.html import format_html
from .models import Category, Product, ProductImage, Order, OrderItem


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 5
    fields = ['image', 'alt']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ['price']
    
    def has_add_permission(self, request):
        return False  


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'parent', 'sort_order']
    list_filter = ['parent']
    search_fields = ['name']
    list_editable = ['sort_order']


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'stock', 'featured', 'created_at']
    list_filter = ['category', 'featured', 'created_at']
    search_fields = ['name', 'article']
    list_editable = ['price', 'stock', 'featured']
    inlines = [ProductImageInline]
    
    fieldsets = (
        ('Основное', {
            'fields': ('category', 'name', 'article', 'featured')
        }),
        ('Описание', {
            'fields': ('short_desc', 'full_desc')
        }),
        ('Цены и склад', {
            'fields': ('price', 'old_price', 'stock')
        }),
    )


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'client_badge', 'total_price', 'status_badge', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['id', 'client_name', 'phone', 'email']
    inlines = [OrderItemInline]
    readonly_fields = ['created_at']
    
    actions = ['mark_new', 'mark_paid', 'mark_sent', 'mark_delivered', 'mark_cancelled']
    
    def client_badge(self, obj):
        return format_html(
            '<span style="font-weight: 600; color: #00d4ff">{}</span>',
            obj.client_name
        )
    client_badge.short_description = 'Клиент'
    
    def status_badge(self, obj):
        colors = {
            'new': '#17a2b8',      # синий
            'paid': '#28a745',     # зеленый
            'sent': '#ffc107',     # желтый
            'delivered': '#20c997',# бирюзовый
            'cancelled': '#dc3545' # красный
        }
        color = colors.get(obj.status, '#6c757d')
        return format_html(
            '<span class="badge" style="background: {}; color: white; padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 600;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_badge.short_description = 'Статус'
    
    def mark_new(self, request, queryset):
        count = queryset.update(status='new')
        self.message_user(request, f'{count} заказов(а) помечено как "Новый"')
    mark_new.short_description = '🔄 Пометить как "Новый"'
    
    def mark_paid(self, request, queryset):
        count = queryset.update(status='paid')
        self.message_user(request, f'{count} заказов(а) помечено как "Оплачен"')
    mark_paid.short_description = '✅ Пометить как "Оплачен"'
    
    def mark_sent(self, request, queryset):
        count = queryset.update(status='sent')
        self.message_user(request, f'{count} заказов(а) помечено как "Отправлен"')
    mark_sent.short_description = '📦 Пометить как "Отправлен"'
    
    def mark_delivered(self, request, queryset):
        count = queryset.update(status='delivered')
        self.message_user(request, f'{count} заказов(а) помечено как "Доставлен"')
    mark_delivered.short_description = '📋 Пометить как "Доставлен"'
    
    def mark_cancelled(self, request, queryset):
        count = queryset.update(status='cancelled')
        self.message_user(request, f'{count} заказов(а) помечено как "Отменен"')
    mark_cancelled.short_description = '❌ Пометить как "Отменен"'

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'quantity', 'price']
    list_filter = ['order']
    search_fields = ['product__name']
