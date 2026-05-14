from django import forms
from .models import Product, Category, Supplier, StockTransaction

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['sku', 'name', 'description', 'category', 'supplier', 
                 'cost_price', 'selling_price', 'quantity', 'minimum_stock_level', 
                 'maximum_stock_level', 'location', 'status']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'cost_price': forms.NumberInput(attrs={'step': '0.01'}),
            'selling_price': forms.NumberInput(attrs={'step': '0.01'}),
        }
    
    def clean_sku(self):
        sku = self.cleaned_data.get('sku')
        if Product.objects.filter(sku=sku).exclude(id=self.instance.id).exists():
            raise forms.ValidationError('Product with this SKU already exists.')
        return sku
    
    def clean(self):
        cleaned_data = super().clean()
        selling_price = cleaned_data.get('selling_price')
        cost_price = cleaned_data.get('cost_price')
        
        if selling_price and cost_price and selling_price < cost_price:
            raise forms.ValidationError('Selling price cannot be less than cost price.')
        
        return cleaned_data

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description']

class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact_person', 'email', 'phone', 'address']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

class QuantityUpdateForm(forms.Form):
    quantity = forms.IntegerField(min_value=0, label='New Quantity')
    notes = forms.CharField(widget=forms.Textarea, required=False, label='Notes')
    
    def __init__(self, *args, **kwargs):
        self.product = kwargs.pop('product', None)
        super().__init__(*args, **kwargs)

class StockTransactionForm(forms.ModelForm):
    class Meta:
        model = StockTransaction
        fields = ['transaction_type', 'quantity', 'notes']
        widgets = {
            'notes': forms.Textarea(attrs={'rows': 2}),
        }