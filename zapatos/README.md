# Backend tienda de calzado (Django) - CRUD Administrador y Vendedor

## Arrancar
    pip install django pillow
    python manage.py migrate
    python manage.py createsuperuser      # este usuario queda con rol "admin" automaticamente
    python manage.py runserver
Entra a http://127.0.0.1:8000/  (te manda a /login/).
Desde "Usuarios" el admin crea los vendedores.

## Quien puede hacer que
| Modulo      | URL          | Administrador | Vendedor              |
|-------------|--------------|---------------|-----------------------|
| Usuarios    | /usuarios/   | CRUD          | -                     |
| Pedidos     | /pedidos/    | CRUD          | -                     |
| Categorias  | /categorias/ | CRUD          | solo ver              |
| Productos   | /productos/  | CRUD          | solo ver              |
| Inventario  | /inventario/ | CRUD          | solo ver              |
| Clientes    | /clientes/   | CRUD          | CRUD                  |
| Ventas      | /ventas/     | ve todas      | crea/ve/anula las suyas |

Reglas ya implementadas: la venta descuenta el inventario, valida stock ("Talla no disponible"),
calcula el total y al anular devuelve el stock. Si un registro tiene datos asociados, no se borra (se protege).

## Donde tocar
- tienda/models.py  -> tablas
- tienda/views.py   -> la funcion crud(...) genera lista/crear/editar/eliminar de cada modelo
- tienda/templates/tienda/ -> HTML sin diseño (aqui le pones tu CSS/Bootstrap)
