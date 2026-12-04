# Rutas de usuarios. El PRIMER administrador no se puede crear por la API (nadie tendría permiso
# para asignarle el rol): se asigna directamente en la base de datos:
#     UPDATE users SET role = 'ADMIN' WHERE email = 'admin@postobon.com';
from flask import Blueprint, g, jsonify, request

from src.models.users import Role, Users
from src.utils.auth import role_required, token_required
from src.utils.responses import error_response, paginated_response, read_pagination, validation_error_response

users_bp = Blueprint('users_v1', __name__, url_prefix='/api/v1')

# Roles que un ADMIN puede asignar (PENDING es solo el estado inicial)
ASSIGNABLE_ROLES = [Role.ADMIN.value, Role.SELLER.value]


def user_to_json(user):
    return {
        'id': user.id,
        'email': user.email,
        'name': user.name,
        'role': user.role,
        'active': user.active,
    }


# GET /api/v1/users → listar usuarios (solo ADMIN, para saber a quién asignarle rol)
@users_bp.route('/users', methods=['GET'])
@token_required
@role_required(Role.ADMIN)
def get_users():
    page, per_page, errors = read_pagination(request)
    if errors:
        return validation_error_response(errors)
    users, total = Users.get_paginated(page, per_page)
    return paginated_response(users, user_to_json, page, per_page, total, 'users')


# PUT /api/v1/users/<user_id>/role → asignar rol ADMIN o SELLER (solo ADMIN)
@users_bp.route('/users/<int:user_id>/role', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def assign_role(user_id):
    user = Users.get_by_id(user_id)
    if not user:
        return error_response('User not found', 404)

    # Un ADMIN no puede cambiar su propio rol (así el sistema no se queda sin administradores)
    if user.id == g.current_user.id:
        return error_response('You cannot change your own role', 400)

    data = request.get_json(silent=True) or {}
    role = data.get('role')

    # Primero se valida y después se asigna (el usuario queda intacto si hay error)
    errors = {}
    if not role:
        errors['role'] = 'role is required'
    else:
        role = str(role).strip().upper()     # acepta "seller" o "Seller"
        if role not in ASSIGNABLE_ROLES:
            errors['role'] = 'role must be one of: ADMIN, SELLER'
    if errors:
        return validation_error_response(errors)

    user.role = role
    user.update()
    return jsonify(user_to_json(user)), 200
