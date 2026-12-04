from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.forms import inlineformset_factory
from .models import Usuario, Categoria, Producto, ProductoTalla, Cliente, Venta, DetalleVenta, Pedido

CAMPOS_USUARIO = ('username', 'first_name', 'last_name', 'email', 'telefono', 'rol', 'is_active')


class UsuarioCrearForm(UserCreationForm):
    class Meta:
        model = Usuario
        fields = CAMPOS_USUARIO


class UsuarioEditarForm(forms.ModelForm):
    class Meta:
        model = Usuario
        fields = CAMPOS_USUARIO


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = '__all__'


class ProductoForm(forms.ModelForm):
    class Meta:
        model = Producto
        fields = '__all__'


class ProductoTallaForm(forms.ModelForm):
    class Meta:
        model = ProductoTalla
        fields = '__all__'


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = '__all__'


class PedidoForm(forms.ModelForm):
    class Meta:
        model = Pedido
        exclude = ('fecha_creacion',)
        widgets = {
            'fecha_envio': forms.DateInput(attrs={'type': 'date'}),
            'fecha_entrega': forms.DateInput(attrs={'type': 'date'}),
        }


class VentaForm(forms.ModelForm):
    class Meta:
        model = Venta
        fields = ('cliente',)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['cliente'].queryset = Cliente.objects.filter(activo=True)


class DetalleVentaForm(forms.ModelForm):
    class Meta:
        model = DetalleVenta
        fields = ('producto_talla', 'cantidad')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['producto_talla'].queryset = ProductoTalla.objects.filter(
            producto__activo=True, cantidad__gt=0).select_related('producto')


DetalleVentaFormSet = inlineformset_factory(
    Venta, DetalleVenta, form=DetalleVentaForm, extra=3, can_delete=False)
