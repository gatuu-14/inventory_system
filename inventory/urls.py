from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    # Dashboard
    path('', views.dashboard, name='dashboard'),
    
    # Product URLs
    path('products/', views.product_list, name='product_list'),
    path('products/add/', views.product_add, name='product_add'),
    path('products/<int:pk>/update/', views.product_update, name='product_update'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('products/<int:pk>/update-quantity/', views.update_quantity, name='update_quantity'),
    
    # Stock Alerts
    path('low-stock/', views.low_stock_alerts, name='low_stock_alerts'),
    
    # Categories
    path('categories/', views.category_list, name='category_list'),
    
    # Suppliers
    path('suppliers/', views.supplier_list, name='supplier_list'),
    
    # Transactions
    path('transactions/', views.transaction_history, name='transaction_history'),
    path('transactions/product/<int:product_id>/', views.transaction_history, name='product_transactions'),
    
    # Authentication
    path('login/', views.custom_login, name='login'),
    path('logout/', views.custom_logout, name='logout'),
]