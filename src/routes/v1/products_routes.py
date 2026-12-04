from flask import Blueprint, jsonify, request

from src.models.categories import Categories
from src.models.products import Products
from src.models.users import Role
from src.utils.auth import role_required, token_required
from src.utils.responses import (error_response, is_number, paginated_response, read_pagination,
                                 validation_error_response)

# Blueprint versión 1: escucha las peticiones HTTP que llegan a /api/v1/products
products_bp = Blueprint('products_v1', __name__, url_prefix='/api/v1')


def product_to_json(product):
    """Convierte un repuesto (objeto del modelo) en un diccionario para responder en JSON."""
    return {
        'id': product.id,
        'name': product.name,
        'description': product.description,
        'price': product.price,
        'stock': product.stock,
        'category_id': product.category_id,
        'active': product.active,
    }


def validate_number(value, field, errors):
    """Regla del profe (R2): 'obligatorio' se valida con `is None`, porque el 0 SÍ es un valor válido."""
    if not is_number(value):
        errors[field] = f'{field} must be a number'
    elif float(value) < 0:
        errors[field] = f'{field} must be a non-negative number'


# GET /api/v1/products?page=1&per_page=3 → listar repuestos por páginas (ADMIN y SELLER)
@products_bp.route('/products', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_products():
    page, per_page, errors = read_pagination(request)
    if errors:
        return validation_error_response(errors)
    products, total = Products.get_paginated(page, per_page)    # la RUTA le pide los datos al MODELO
    return paginated_response(products, product_to_json, page, per_page, total, 'products')


# GET /api/v1/products/<id> → un repuesto (ADMIN y SELLER)
@products_bp.route('/products/<int:product_id>', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_product_by_id(product_id):
    product = Products.get_by_id(product_id)
    if not product:
        return error_response('Product not found', 404)
    return jsonify(product_to_json(product)), 200


# POST /api/v1/products → crear un repuesto (solo ADMIN)
@products_bp.route('/products', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def post_products():
    data = request.get_json(silent=True) or {}
    name = data.get('name')
    description = data.get('description')
    price = data.get('price')
    stock = data.get('stock', 0)          # si no llega, empieza en 0
    category_id = data.get('category_id')

    # Se juntan TODOS los errores y se responde una sola vez
    errors = {}

    if not name:
        errors['name'] = 'name is required'
    elif Products.get_by_name(name):
        errors['name'] = 'name must be unique'

    if price is None:                       # R2: el precio 0 es válido
        errors['price'] = 'price is required'
    else:
        validate_number(price, 'price', errors)

    validate_number(stock, 'stock', errors)

    if category_id is None or category_id == '':
        errors['category_id'] = 'category_id is required'
    elif not Categories.get_by_id(category_id):     # R3: la llave foránea se verifica ANTES de guardar
        errors['category_id'] = 'category_id does not exist'

    if errors:
        return validation_error_response(errors)

    # El MODELO se encarga de guardar en la base de datos
    new_product = Products(name=name, description=description, price=float(price),
                           stock=float(stock), category_id=category_id)
    new_product.save()
    return jsonify(product_to_json(new_product)), 201


# PUT /api/v1/products/<id> → actualizar un repuesto (solo ADMIN). Solo cambia los campos que llegan.
@products_bp.route('/products/<int:product_id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def put_products(product_id):
    product = Products.get_by_id(product_id)
    if not product:
        return error_response('Product not found', 404)

    data = request.get_json(silent=True) or {}
    name = data.get('name')
    description = data.get('description')
    price = data.get('price')
    stock = data.get('stock')
    category_id = data.get('category_id')
    active = data.get('active')

    # R1: VALIDAR PRIMERO, ASIGNAR DESPUÉS. No se toca `product` hasta que no haya errores,
    # porque la sesión de SQLAlchemy es una sola y un cambio a medias se intentaría guardar después.
    errors = {}

    if name is not None:
        if not str(name).strip():
            errors['name'] = 'name cannot be empty'
        elif name != product.name and Products.get_by_name(name):   # solo si cambió
            errors['name'] = 'name must be unique'

    if price is not None:
        validate_number(price, 'price', errors)

    if stock is not None:
        validate_number(stock, 'stock', errors)

    if category_id is not None and not Categories.get_by_id(category_id):
        errors['category_id'] = 'category_id does not exist'

    if active is not None and active not in (0, 1):
        errors['active'] = 'active must be 0 or 1'

    if errors:
        return validation_error_response(errors)    # el repuesto sigue intacto

    # Sin errores: se asignan solo los campos que llegaron
    if name is not None:
        product.name = name
    if description is not None:
        product.description = description
    if price is not None:
        product.price = float(price)
    if stock is not None:
        product.stock = float(stock)
    if category_id is not None:
        product.category_id = category_id
    if active is not None:
        product.active = active
    product.update()
    return jsonify(product_to_json(product)), 200
