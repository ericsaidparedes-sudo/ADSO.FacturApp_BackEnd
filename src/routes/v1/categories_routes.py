from flask import Blueprint, jsonify, request

from src.models.categories import Categories
from src.models.users import Role
from src.utils.auth import role_required, token_required
from src.utils.responses import error_response, paginated_response, read_pagination, validation_error_response

# Blueprint versión 1: escucha las peticiones HTTP que llegan a /api/v1/categories
categories_bp = Blueprint('categories_v1', __name__, url_prefix='/api/v1')


def category_to_json(category):
    return {
        'id': category.id,
        'name': category.name,
        'description': category.description,
        'active': category.active,
    }


# GET /api/v1/categories?page=1&per_page=3 → listar categorías (ADMIN y SELLER)
@categories_bp.route('/categories', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_categories():
    page, per_page, errors = read_pagination(request)
    if errors:
        return validation_error_response(errors)
    categories, total = Categories.get_paginated(page, per_page)
    return paginated_response(categories, category_to_json, page, per_page, total, 'categories')


# GET /api/v1/categories/<id> → una categoría (ADMIN y SELLER)
@categories_bp.route('/categories/<int:category_id>', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_category_by_id(category_id):
    category = Categories.get_by_id(category_id)
    if not category:
        return error_response('Category not found', 404)
    return jsonify(category_to_json(category)), 200


# POST /api/v1/categories → crear una categoría (solo ADMIN)
@categories_bp.route('/categories', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def post_categories():
    data = request.get_json(silent=True) or {}
    name = data.get('name')
    description = data.get('description')

    errors = {}
    if not name or not str(name).strip():
        errors['name'] = 'name is required'
    elif len(str(name)) > 255:
        errors['name'] = 'name must be at most 255 characters'
    elif Categories.get_by_name(name):
        errors['name'] = 'name must be unique'

    if errors:
        return validation_error_response(errors)

    new_category = Categories(name=name, description=description)
    new_category.save()
    return jsonify(category_to_json(new_category)), 201


# PUT /api/v1/categories/<id> → actualizar una categoría (solo ADMIN). Solo cambia los campos que llegan.
@categories_bp.route('/categories/<int:category_id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def put_categories(category_id):
    category = Categories.get_by_id(category_id)
    if not category:
        return error_response('Category not found', 404)

    data = request.get_json(silent=True) or {}
    name = data.get('name')
    description = data.get('description')
    active = data.get('active')

    # R1: validar primero, asignar después
    errors = {}
    if name is not None:
        if not str(name).strip():
            errors['name'] = 'name cannot be empty'
        elif name != category.name and Categories.get_by_name(name):
            errors['name'] = 'name must be unique'

    if active is not None and active not in (0, 1):
        errors['active'] = 'active must be 0 or 1'

    if errors:
        return validation_error_response(errors)

    if name is not None:
        category.name = name
    if description is not None:
        category.description = description
    if active is not None:
        category.active = active
    category.update()
    return jsonify(category_to_json(category)), 200
