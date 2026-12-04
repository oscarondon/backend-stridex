from django.contrib.auth.models import AbstractUser
from django.db import models


class Usuario(AbstractUser):
    ROLES = [('admin', 'Administrador'), ('vendedor', 'Vendedor'), ('cliente', 'Cliente')]
    rol = models.CharField(max_length=10, choices=ROLES, default='vendedor')
    telefono = models.CharField(max_length=20, blank=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.rol = 'admin'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.username} ({self.get_rol_display()})'


class Categoria(models.Model):
    nombre = models.CharField(max_length=60, unique=True)  # deportivas, casuales, formales...

    def __str__(self):
        return self.nombre


class Producto(models.Model):
    nombre = models.CharField(max_length=120)
    descripcion = models.TextField(blank=True)
    precio = models.DecimalField(max_digits=10, decimal_places=2)
    imagen = models.ImageField(upload_to='productos/', blank=True, null=True)
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class ProductoTalla(models.Model):
    """Inventario: cantidad disponible por producto y talla."""
    producto = models.ForeignKey(Producto, on_delete=models.CASCADE, related_name='tallas')
    talla = models.CharField(max_length=5)
    cantidad = models.PositiveIntegerField(default=0)

    class Meta:
        unique_together = ('producto', 'talla')

    def __str__(self):
        return f'{self.producto.nombre} - talla {self.talla} ({self.cantidad} uds)'


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    telefono = models.CharField(max_length=20)
    correo = models.EmailField(blank=True)
    direccion = models.CharField(max_length=200, blank=True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return self.nombre


class Venta(models.Model):
    ESTADOS = [('activa', 'Activa'), ('anulada', 'Anulada')]
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT)
    vendedor = models.ForeignKey(Usuario, on_delete=models.PROTECT)
    fecha = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    estado = models.CharField(max_length=10, choices=ESTADOS, default='activa')

    def __str__(self):
        return f'Venta #{self.pk}'


class DetalleVenta(models.Model):
    venta = models.ForeignKey(Venta, on_delete=models.CASCADE, related_name='detalles')
    producto_talla = models.ForeignKey(ProductoTalla, on_delete=models.PROTECT)
    cantidad = models.PositiveIntegerField()
    precio_unitario = models.DecimalField(max_digits=10, decimal_places=2)

    @property
    def subtotal(self):
        return self.cantidad * self.precio_unitario


class Pedido(models.Model):
    ESTADOS = [('pendiente', 'Pendiente'), ('confirmado', 'Confirmado'),
               ('enviado', 'Enviado'), ('entregado', 'Entregado')]
    ENVIOS = [('municipal', 'Municipal'), ('departamental', 'Departamental'), ('nacional', 'Nacional')]
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT)
    direccion_entrega = models.CharField(max_length=200)
    tipo_envio = models.CharField(max_length=15, choices=ENVIOS, default='municipal')
    estado = models.CharField(max_length=12, choices=ESTADOS, default='pendiente')
    comprobante_pago = models.ImageField(upload_to='comprobantes/', blank=True, null=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_envio = models.DateField(blank=True, null=True)
    fecha_entrega = models.DateField(blank=True, null=True)

    def __str__(self):
        return f'Pedido #{self.pk}'
