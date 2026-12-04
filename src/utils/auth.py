from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, g, jsonify, request

from src.models.users import Role, Users


def generate_token(user, expires_in_hours=2):
    """Genera el token JWT del usuario (la "tarjeta de visitante" que dura 2 horas)."""
    payload = {
        'user_id': user.id,
        'email': user.email,
        'role': user.role,
        'iat': datetime.now(tz=timezone.utc),                                    # cuándo se creó
        'exp': datetime.now(tz=timezone.utc) + timedelta(hours=expires_in_hours),  # cuándo vence
    }
    return jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')


def token_required(f):
    """Decorador: exige un token válido en el encabezado  Authorization: Bearer <token>.

    Si todo está bien, guarda el usuario en g.current_user (vive solo durante esta petición).
    Responde 401 si falta el token, es falso, venció, el usuario no existe o está inactivo.

    Uso (el orden importa: primero la ruta y debajo token_required):
        @clients_bp.route('/clients', methods=['GET'])
        @token_required
        def get_clients(): ...
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        token = None
        parts = request.headers.get('Authorization', '').split()
        if len(parts) == 2 and parts[0].lower() == 'bearer':
            token = parts[1]

        if not token:
            return jsonify({'success': False, 'message': 'Token is missing!'}), 401

        try:
            payload = jwt.decode(token, current_app.config['JWT_SECRET_KEY'], algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            return jsonify({'success': False, 'message': 'Token has expired!'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'success': False, 'message': 'Invalid token!'}), 401

        current_user = Users.get_by_id(payload['user_id'])
        if not current_user:
            return jsonify({'success': False, 'message': 'User not found!'}), 401
        if current_user.active != 1:   # un usuario desactivado no puede seguir usando su token
            return jsonify({'success': False, 'message': 'User is inactive!'}), 401

        g.current_user = current_user
        return f(*args, **kwargs)

    return decorated


def role_required(*roles):
    """Decorador: solo deja pasar a los usuarios cuyo rol esté en `roles`.

    Va DEBAJO de @token_required (lee g.current_user). Responde 403 si el rol no tiene permiso.
    Un usuario PENDING siempre recibe 403 porque PENDING nunca se pasa como rol permitido.

    Uso:
        @token_required
        @role_required(Role.ADMIN)                  # solo ADMIN
        @role_required(Role.ADMIN, Role.SELLER)     # ADMIN o SELLER
    """
    allowed_roles = [role.value if isinstance(role, Role) else role for role in roles]

    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            current_user = getattr(g, 'current_user', None)
            if current_user is None:
                return jsonify({'success': False,
                                'message': 'role_required must be placed below token_required'}), 500

            if current_user.role not in allowed_roles:
                return jsonify({'success': False,
                                'message': 'You do not have permission to perform this action'}), 403

            return f(*args, **kwargs)

        return decorated

    return decorator
