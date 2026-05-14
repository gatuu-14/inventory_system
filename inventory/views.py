from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, Sum, F
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Product, Category, Supplier, StockTransaction, StockAlert
from .forms import ProductForm, CategoryForm, SupplierForm, QuantityUpdateForm, StockTransactionForm

def is_admin(user):
    return user.is_superuser or user.is_staff

@login_required
def dashboard(request):
    """Main dashboard with inventory overview"""
    # Get statistics
    total_products = Product.objects.count()
    low_stock_products = Product.objects.filter(quantity__lte=F('minimum_stock_level')).count()
    out_of_stock_products = Product.objects.filter(quantity=0).count()
    total_value = Product.objects.aggregate(total=Sum(F('quantity') * F('selling_price')))['total'] or 0
    
    # Get recent transactions
    recent_transactions = StockTransaction.objects.select_related('product', 'user')[:10]
    
    # Get low stock alerts
    low_stock_items = Product.objects.filter(quantity__lte=F('minimum_stock_level'))[:5]
    
    context = {
        'total_products': total_products,
        'low_stock_products': low_stock_products,
        'out_of_stock_products': out_of_stock_products,
        'total_value': total_value,
        'recent_transactions': recent_transactions,
        'low_stock_items': low_stock_items,
    }
    return render(request, 'inventory/dashboard.html', context)

@login_required
def product_list(request):
    """List all products with search and filter"""
    products = Product.objects.select_related('category', 'supplier').all()
    
    # Search functionality
    search_query = request.GET.get('search', '')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(sku__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    # Filter by category
    category_filter = request.GET.get('category', '')
    if category_filter:
        products = products.filter(category__id=category_filter)
    
    # Filter by stock status
    stock_status = request.GET.get('stock_status', '')
    if stock_status == 'low':
        products = products.filter(quantity__lte=F('minimum_stock_level'))
    elif stock_status == 'out':
        products = products.filter(quantity=0)
    elif stock_status == 'healthy':
        products = products.filter(quantity__gt=F('minimum_stock_level'))
    
    # Pagination
    paginator = Paginator(products, 20)
    page_number = request.GET.get('page')
    products_page = paginator.get_page(page_number)
    
    categories = Category.objects.all()
    
    context = {
        'products': products_page,
        'categories': categories,
        'search_query': search_query,
        'category_filter': category_filter,
        'stock_status': stock_status,
    }
    return render(request, 'inventory/product_list.html', context)

@login_required
def product_add(request):
    """Add new product"""
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            product = form.save()
            
            # Create initial stock transaction
            if product.quantity > 0:
                StockTransaction.objects.create(
                    product=product,
                    transaction_type='IN',
                    quantity=product.quantity,
                    previous_quantity=0,
                    new_quantity=product.quantity,
                    notes='Initial stock entry',
                    user=request.user
                )
            
            messages.success(request, f'Product {product.name} added successfully!')
            return redirect('product_list')
    else:
        form = ProductForm()
    
    return render(request, 'inventory/product_add.html', {'form': form})

@login_required
def product_update(request, pk):
    """Update product information"""
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f'Product {product.name} updated successfully!')
            return redirect('product_list')
    else:
        form = ProductForm(instance=product)
    
    return render(request, 'inventory/product_update.html', {'form': form, 'product': product})

@login_required
def update_quantity(request, pk):
    """Update product quantity"""
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        form = QuantityUpdateForm(request.POST, product=product)
        if form.is_valid():
            new_quantity = form.cleaned_data['quantity']
            notes = form.cleaned_data['notes']
            old_quantity = product.quantity
            
            # Determine transaction type
            if new_quantity > old_quantity:
                trans_type = 'IN'
                quantity_change = new_quantity - old_quantity
            elif new_quantity < old_quantity:
                trans_type = 'OUT'
                quantity_change = old_quantity - new_quantity
            else:
                messages.info(request, 'Quantity unchanged.')
                return redirect('product_list')
            
            # Update product quantity
            product.quantity = new_quantity
            product.last_restocked = timezone.now() if new_quantity > old_quantity else product.last_restocked
            product.save()
            
            # Create transaction record
            StockTransaction.objects.create(
                product=product,
                transaction_type=trans_type,
                quantity=quantity_change,
                previous_quantity=old_quantity,
                new_quantity=new_quantity,
                notes=notes,
                user=request.user
            )
            
            # Create stock alert if needed
            if product.is_low_stock():
                StockAlert.objects.create(
                    product=product,
                    alert_type='LOW_STOCK',
                    message=f'Stock level is {product.quantity} units, below minimum {product.minimum_stock_level}'
                )
            
            messages.success(request, f'Stock updated successfully! New quantity: {new_quantity}')
            return redirect('product_list')
    else:
        form = QuantityUpdateForm(initial={'quantity': product.quantity})
    
    return render(request, 'inventory/update_quantity.html', {'form': form, 'product': product})

@login_required
def low_stock_alerts(request):
    """View low stock alerts"""
    low_stock_products = Product.objects.filter(quantity__lte=F('minimum_stock_level'))
    out_of_stock_products = Product.objects.filter(quantity=0)
    
    # Get unresolved alerts
    alerts = StockAlert.objects.filter(is_resolved=False).select_related('product')[:50]
    
    if request.method == 'POST':
        alert_id = request.POST.get('resolve_alert')
        if alert_id:
            alert = get_object_or_404(StockAlert, pk=alert_id)
            alert.is_resolved = True
            alert.resolved_at = timezone.now()
            alert.save()
            messages.success(request, 'Alert marked as resolved.')
            return redirect('low_stock_alerts')
    
    context = {
        'low_stock_products': low_stock_products,
        'out_of_stock_products': out_of_stock_products,
        'alerts': alerts,
    }
    return render(request, 'inventory/low_stock.html', context)

@login_required
def category_list(request):
    """Manage categories"""
    categories = Category.objects.all().annotate(product_count=models.Count('products'))
    
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category added successfully!')
            return redirect('category_list')
    else:
        form = CategoryForm()
    
    return render(request, 'inventory/category_list.html', {'categories': categories, 'form': form})

@login_required
def supplier_list(request):
    """Manage suppliers"""
    suppliers = Supplier.objects.all().annotate(product_count=models.Count('products'))
    
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Supplier added successfully!')
            return redirect('supplier_list')
    else:
        form = SupplierForm()
    
    return render(request, 'inventory/supplier_list.html', {'suppliers': suppliers, 'form': form})

@login_required
def transaction_history(request, product_id=None):
    """View stock transaction history"""
    if product_id:
        transactions = StockTransaction.objects.filter(product_id=product_id).select_related('product', 'user')
        product = get_object_or_404(Product, pk=product_id)
        title = f'Transaction History - {product.name}'
    else:
        transactions = StockTransaction.objects.all().select_related('product', 'user')
        product = None
        title = 'All Transactions'
    
    paginator = Paginator(transactions, 50)
    page_number = request.GET.get('page')
    transactions_page = paginator.get_page(page_number)
    
    context = {
        'transactions': transactions_page,
        'product': product,
        'title': title,
    }
    return render(request, 'inventory/transaction_history.html', context)

@login_required
def product_delete(request, pk):
    """Delete product (admin only)"""
    if not request.user.is_superuser:
        messages.error(request, 'You do not have permission to delete products.')
        return redirect('product_list')
    
    product = get_object_or_404(Product, pk=pk)
    
    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'Product {product_name} deleted successfully!')
        return redirect('product_list')
    
    return render(request, 'inventory/product_delete.html', {'product': product})

def custom_login(request):
    """Custom login view"""
    from django.contrib.auth.views import LoginView
    return LoginView.as_view(template_name='inventory/login.html')(request)

def custom_logout(request):
    """Custom logout view"""
    from django.contrib.auth.views import LogoutView
    return LogoutView.as_view(next_page='login')(request)
