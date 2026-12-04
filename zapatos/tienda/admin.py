from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from . import models

admin.site.register(models.Usuario, UserAdmin)
for m in (models.Categoria, models.Producto, models.ProductoTalla, models.Cliente, models.Venta, models.Pedido):
    admin.site.register(m)
