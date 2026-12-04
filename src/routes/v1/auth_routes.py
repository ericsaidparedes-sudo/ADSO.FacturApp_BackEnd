from flask import Blueprint, jsonify, request

from src.models.users import Role, Users
from src.utils.auth import generate_token
from src.utils.responses import error_response, validation_error_response

auth_bp = Blueprint('auth_v1', __name__, url_prefix='/api/v1')


# POST /api/v1/register → registrar un usuario (queda PENDING hasta que un ADMIN le asigne rol)
@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json(silent=True) or {}
    email = data.get('email')
    password = data.get('password')
    name = data.get('name')
    # El rol NO se lee del body: si no, cualquiera podría registrarse como ADMIN

    errors = {}
    if not email:
        errors['email'] = 'email is required'
    elif '@' not in str(email):
        errors['email'] = 'email is not valid'
    elif Users.get_by_email(email):
        errors['email'] = 'email already registered'

    if not password:
        errors['password'] = 'password is required'
    elif len(str(password)) < 6:
        errors['password'] = 'password must be at least 6 characters long'

    if not name:
        errors['name'] = 'name is required'

    if errors:
        return validation_error_response(errors)

    new_user = Users(email=email, password=password, name=name, role=Role.PENDING.value)
    new_user.save()

    # No se devuelve la contraseña ni el hash
    return jsonify({'success': True, 'message': 'User registered successfully'}), 201


# POST /api/v1/login → iniciar sesión y recibir el token
@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json(silent=True) or {}
    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return error_response('Email and password are required', 400)

    user = Users.get_by_email(email)
    # Mensaje GENÉRICO: no se dice si falló el email o la contraseña (protege contra fuerza bruta)
    if not user or not user.check_password(password):
        return error_response('Invalid email or password', 401)

    if user.active != 1:
        return error_response('User is inactive!', 401)

    return jsonify({
        'access_token': generate_token(user),
        'token_type': 'Bearer',
        'expires_in': 7200,   # 2 horas en segundos
        'user': {
            'id': user.id,
            'email': user.email,
            'name': user.name,
            'role': user.role,
        },
    }), 200
