"""Respuestas que se repiten en todas las rutas (para no repetir código: principio DRY)."""
from flask import jsonify


def validation_error_response(errors):
    """400: errores de validación, un mensaje por campo."""
    return jsonify({
        'success': False,
        'message': 'Errors in data validation',
        'validation-errors': errors,
    }), 400


def error_response(message, status):
    """Error simple, por ejemplo 404 'Client not found' o 409 'Invoice is completed...'."""
    return jsonify({'success': False, 'message': message}), status


def paginated_response(items, to_json, page, per_page, total, resource):
    """200: lista paginada { data: [...], meta: {...} }."""
    total_pages = (total + per_page - 1) // per_page    # división redondeando hacia arriba
    return jsonify({
        'data': [to_json(item) for item in items],
        'meta': {
            'page': page,
            'per_page': per_page,
            'total_pages': total_pages,
            f'total_{resource}': total,
            'has_next': page < total_pages,
            'has_prev': page > 1,
        },
    }), 200


def read_pagination(request):
    """Lee ?page=&per_page= de la URL y los valida. Devuelve (page, per_page, errores)."""
    page = request.args.get('page', default=1, type=int)
    per_page = request.args.get('per_page', default=3, type=int)
    errors = {}
    if page < 1:
        errors['page'] = 'page must be 1 or greater'
    if per_page < 1 or per_page > 100:
        errors['per_page'] = 'per_page must be between 1 and 100'
    return page, per_page, errors


def is_number(value):
    """True si el valor se puede convertir a número (y no es True/False)."""
    if isinstance(value, bool):
        return False
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False
