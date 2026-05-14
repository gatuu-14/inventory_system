from django.contrib import admin
from .models import Category, Supplier, Product, StockTransaction, StockAlert

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_person', 'email', 'phone']
    search_fields = ['name', 'contact_person']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['sku', 'name', 'category', 'quantity', 'minimum_stock_level', 'selling_price', 'is_low_stock']
    list_filter = ['category', 'status', 'created_at']
    search_fields = ['sku', 'name']
    readonly_fields = ['total_value']
    
    def total_value(self, obj):
        return obj.total_value()

@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ['product', 'transaction_type', 'quantity', 'user', 'created_at']
    list_filter = ['transaction_type', 'created_at']
    search_fields = ['product__name', 'user__username']
    readonly_fields = ['product', 'transaction_type', 'quantity', 'previous_quantity', 'new_quantity', 'user']

@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = ['product', 'alert_type', 'is_resolved', 'created_at']
    list_filter = ['alert_type', 'is_resolved']
    search_fields = ['product__name']
