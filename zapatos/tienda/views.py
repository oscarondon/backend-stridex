from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import ProtectedError
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import path, reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DeleteView

from . import forms
from .models import (Usuario, Categoria, Producto, ProductoTalla, Cliente,
                     Venta, Pedido)


# ---------------------------------------------------------------- permisos
class RolMixin(LoginRequiredMixin, UserPassesTestMixin):
    roles = ()

    def test_func(self):
        return self.request.user.rol in self.roles


def rol_requerido(*roles):
    """Decorador para vistas de funcion."""
    def deco(vista):
        @login_required
        def envoltura(request, *a, **kw):
            if request.user.rol not in roles:
                raise PermissionDenied
            return vista(request, *a, **kw)
        return envoltura
    return deco


# ---------------------------------------------------------------- inicio
@login_required
def inicio(request):
    return render(request, 'tienda/inicio.html')


# ---------------------------------------------------------------- CRUD generico
def crud(prefix, model, titulo, columnas, form, roles_ver, roles_escribir, form_crear=None):
    """
    Genera las 4 vistas (lista, crear, editar, eliminar) de un modelo.
    columnas: lista de (encabezado, nombre_del_campo)
    roles_ver: roles que pueden ver la lista
    roles_escribir: roles que pueden crear/editar/eliminar
    """
    exito = reverse_lazy(f'{prefix}_lista')
    _model = model

    class Lista(RolMixin, ListView):
        roles = roles_ver
        template_name = 'tienda/lista.html'
        context_object_name = 'objetos'

        def get_queryset(self):
            qs = model.objects.all().order_by('-pk')
            q = self.request.GET.get('q')
            if q and hasattr(model, 'nombre'):
                qs = qs.filter(nombre__icontains=q)
            return qs

        def get_context_data(self, **kw):
            ctx = super().get_context_data(**kw)
            ctx.update(titulo=titulo, columnas=columnas, prefix=prefix,
                       puede_escribir=self.request.user.rol in roles_escribir)
            return ctx

    class Crear(RolMixin, CreateView):
        roles = roles_escribir
        form_class = form_crear or form
        template_name = 'tienda/form.html'
        success_url = exito

        def get_context_data(self, **kw):
            return {**super().get_context_data(**kw), 'titulo': f'Crear {titulo}', 'volver': exito}

        def form_valid(self, f):
            messages.success(self.request, 'Registro creado.')
            return super().form_valid(f)

    class Editar(RolMixin, UpdateView):
        roles = roles_escribir
        form_class = form
        model = _model
        template_name = 'tienda/form.html'
        success_url = exito

        def get_context_data(self, **kw):
            return {**super().get_context_data(**kw), 'titulo': f'Editar {titulo}', 'volver': exito}

        def form_valid(self, f):
            messages.success(self.request, 'Registro actualizado.')
            return super().form_valid(f)

    class Eliminar(RolMixin, DeleteView):
        roles = roles_escribir
        model = _model
        template_name = 'tienda/confirmar.html'
        success_url = exito

        def get_context_data(self, **kw):
            return {**super().get_context_data(**kw), 'volver': exito}

        def form_valid(self, f):
            try:
                resp = super().form_valid(f)
                messages.success(self.request, 'Registro eliminado.')
                return resp
            except ProtectedError:
                messages.error(self.request,
                               'No se puede eliminar: tiene registros asociados. Mejor inactivalo.')
                return redirect(exito)

    return [
        path(f'{prefix}/', Lista.as_view(), name=f'{prefix}_lista'),
        path(f'{prefix}/nuevo/', Crear.as_view(), name=f'{prefix}_crear'),
        path(f'{prefix}/<int:pk>/editar/', Editar.as_view(), name=f'{prefix}_editar'),
        path(f'{prefix}/<int:pk>/eliminar/', Eliminar.as_view(), name=f'{prefix}_eliminar'),
    ]


ADMIN = ('admin',)
ADMIN_VEND = ('admin', 'vendedor')

crud_urls = (
    # ---- solo administrador
    crud('usuarios', Usuario, 'Usuario',
         [('Usuario', 'username'), ('Nombre', 'first_name'), ('Correo', 'email'),
          ('Rol', 'rol'), ('Activo', 'is_active')],
         forms.UsuarioEditarForm, ADMIN, ADMIN, form_crear=forms.UsuarioCrearForm)
    + crud('categorias', Categoria, 'Categoria', [('Nombre', 'nombre')],
           forms.CategoriaForm, ADMIN_VEND, ADMIN)
    + crud('productos', Producto, 'Producto',
           [('Nombre', 'nombre'), ('Categoria', 'categoria'), ('Precio', 'precio'), ('Activo', 'activo')],
           forms.ProductoForm, ADMIN_VEND, ADMIN)
    + crud('inventario', ProductoTalla, 'Inventario (talla/stock)',
           [('Producto', 'producto'), ('Talla', 'talla'), ('Cantidad', 'cantidad')],
           forms.ProductoTallaForm, ADMIN_VEND, ADMIN)
    + crud('pedidos', Pedido, 'Pedido',
           [('#', 'pk'), ('Cliente', 'cliente'), ('Envio', 'tipo_envio'), ('Estado', 'estado'),
            ('Fecha envio', 'fecha_envio'), ('Fecha entrega', 'fecha_entrega')],
           forms.PedidoForm, ADMIN, ADMIN)
    # ---- administrador y vendedor
    + crud('clientes', Cliente, 'Cliente',
           [('Nombre', 'nombre'), ('Telefono', 'telefono'), ('Correo', 'correo'), ('Activo', 'activo')],
           forms.ClienteForm, ADMIN_VEND, ADMIN_VEND)
)


# ---------------------------------------------------------------- ventas
@rol_requerido(*ADMIN_VEND)
def venta_lista(request):
    ventas = Venta.objects.select_related('cliente', 'vendedor').order_by('-fecha')
    if request.user.rol == 'vendedor':           # el vendedor solo ve sus ventas
        ventas = ventas.filter(vendedor=request.user)
    return render(request, 'tienda/venta_lista.html', {'ventas': ventas})


@rol_requerido(*ADMIN_VEND)
def venta_crear(request):
    if request.method == 'POST':
        form = forms.VentaForm(request.POST)
        formset = forms.DetalleVentaFormSet(request.POST, instance=Venta())
        if form.is_valid() and formset.is_valid():
            # juntar lineas (si repiten talla, se suman) e ignorar las vacias
            pedido = {}
            for f in formset.forms:
                d = f.cleaned_data
                if d and d.get('producto_talla'):
                    pedido[d['producto_talla'].pk] = pedido.get(d['producto_talla'].pk, 0) + d['cantidad']
            if not pedido:
                messages.error(request, 'Agrega al menos un producto.')
            else:
                try:
                    with transaction.atomic():
                        venta = form.save(commit=False)
                        venta.vendedor = request.user
                        venta.save()
                        total = 0
                        for pk, cant in pedido.items():
                            pt = ProductoTalla.objects.select_for_update().get(pk=pk)
                            if cant > pt.cantidad:
                                raise ValueError(f'Talla no disponible: {pt} (pediste {cant}).')
                            pt.cantidad -= cant          # descuenta inventario
                            pt.save()
                            venta.detalles.create(producto_talla=pt, cantidad=cant,
                                                  precio_unitario=pt.producto.precio)
                            total += cant * pt.producto.precio
                        venta.total = total
                        venta.save()
                    messages.success(request, f'Venta #{venta.pk} registrada.')
                    return redirect('venta_detalle', pk=venta.pk)
                except ValueError as e:
                    messages.error(request, str(e))
    else:
        form = forms.VentaForm()
        formset = forms.DetalleVentaFormSet(instance=Venta())
    return render(request, 'tienda/venta_form.html', {'form': form, 'formset': formset})


@rol_requerido(*ADMIN_VEND)
def venta_detalle(request, pk):
    venta = get_object_or_404(Venta, pk=pk)
    if request.user.rol == 'vendedor' and venta.vendedor != request.user:
        raise PermissionDenied
    return render(request, 'tienda/venta_detalle.html', {'venta': venta})


@rol_requerido(*ADMIN_VEND)
def venta_anular(request, pk):
    venta = get_object_or_404(Venta, pk=pk)
    if request.user.rol == 'vendedor' and venta.vendedor != request.user:
        raise PermissionDenied
    if request.method == 'POST' and venta.estado == 'activa':
        with transaction.atomic():
            for d in venta.detalles.select_related('producto_talla'):
                d.producto_talla.cantidad += d.cantidad   # devuelve al inventario
                d.producto_talla.save()
            venta.estado = 'anulada'
            venta.save()
        messages.success(request, f'Venta #{venta.pk} anulada y stock devuelto.')
    return redirect('venta_detalle', pk=pk)


venta_urls = [
    path('ventas/', venta_lista, name='venta_lista'),
    path('ventas/nueva/', venta_crear, name='venta_crear'),
    path('ventas/<int:pk>/', venta_detalle, name='venta_detalle'),
    path('ventas/<int:pk>/anular/', venta_anular, name='venta_anular'),
]
