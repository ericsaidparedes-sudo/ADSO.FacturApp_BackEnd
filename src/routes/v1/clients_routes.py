from flask import Blueprint, jsonify, request

from src.models.clients import Clients, DocumentType
from src.models.users import Role
from src.utils.auth import role_required, token_required
from src.utils.responses import error_response, paginated_response, read_pagination, validation_error_response

# Blueprint versión 1: escucha las peticiones HTTP que llegan a /api/v1/clients (contratistas)
clients_bp = Blueprint('clients_v1', __name__, url_prefix='/api/v1')

DOCUMENT_TYPES = [t.value for t in DocumentType]          # ['CC', 'NIT', 'CE']
TEXT_FIELDS = ['document_type', 'document_number', 'name', 'email', 'phone', 'address']


def client_to_json(client):
    return {
        'id': client.id,
        'document_type': client.document_type,
        'document_number': client.document_number,
        'name': client.name,
        'email': client.email,
        'phone': client.phone,
        'address': client.address,
        'active': client.active,
    }


def validate_client(data, current_client=None):
    """Valida los datos de un contratista. Se usa en el POST (todo obligatorio) y en el PUT (todo opcional).

    current_client: el contratista que se está actualizando (None si es nuevo).
    """
    is_update = current_client is not None
    errors = {}

    for field in TEXT_FIELDS:
        value = data.get(field)
        if value is None and is_update:
            continue                       # en el PUT, el campo que no llega no se valida ni se cambia
        if value is None or not str(value).strip():
            errors[field] = f'{field} is required'

    document_type = data.get('document_type')
    if 'document_type' not in errors and document_type is not None:
        if str(document_type).upper() not in DOCUMENT_TYPES:
            errors['document_type'] = 'document_type must be one of: CC, NIT, CE'

    document_number = data.get('document_number')
    if 'document_number' not in errors and document_number is not None:
        # Solo se compara con otros contratistas si es nuevo o si el documento CAMBIÓ
        if not is_update or str(document_number) != current_client.document_number:
            if Clients.get_by_document_number(str(document_number)):
                errors['document_number'] = 'document_number must be unique'

    email = data.get('email')
    if 'email' not in errors and email is not None and '@' not in str(email):
        errors['email'] = 'email is not valid'

    phone = data.get('phone')
    if 'phone' not in errors and phone is not None:
        digits = str(phone).replace(' ', '').replace('+', '')
        if not digits.isdigit() or not 7 <= len(digits) <= 15:
            errors['phone'] = 'phone must have between 7 and 15 digits'

    if is_update:
        active = data.get('active')
        # R2: con `if active:` el 0 se ignoraría; por eso se usa `is not None`
        if active is not None and active not in (0, 1):
            errors['active'] = 'active must be 0 or 1'

    return errors


# GET /api/v1/clients?page=1&per_page=3 → listar contratistas (ADMIN y SELLER: la oficina los necesita para las solicitudes)
@clients_bp.route('/clients', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_clients():
    page, per_page, errors = read_pagination(request)
    if errors:
        return validation_error_response(errors)
    clients, total = Clients.get_paginated(page, per_page)
    return paginated_response(clients, client_to_json, page, per_page, total, 'clients')


# GET /api/v1/clients/<id> → un contratista (ADMIN y SELLER)
@clients_bp.route('/clients/<int:client_id>', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_client_by_id(client_id):
    client = Clients.get_by_id(client_id)
    if not client:
        return error_response('Client not found', 404)
    return jsonify(client_to_json(client)), 200


# POST /api/v1/clients → crear un contratista (solo ADMIN)
@clients_bp.route('/clients', methods=['POST'])
@token_required
@role_required(Role.ADMIN)
def post_clients():
    data = request.get_json(silent=True) or {}

    errors = validate_client(data)
    if errors:
        return validation_error_response(errors)

    new_client = Clients(
        document_type=str(data['document_type']).upper(),
        document_number=str(data['document_number']).strip(),
        name=data['name'],
        email=data['email'],
        phone=str(data['phone']),
        address=data['address'],
    )
    new_client.save()
    return jsonify(client_to_json(new_client)), 201


# PUT /api/v1/clients/<id> → actualizar un contratista (solo ADMIN). Solo cambia los campos que llegan.
# Para DESACTIVAR un contratista se envía {"active": 0} (no hay DELETE de contratistas).
@clients_bp.route('/clients/<int:client_id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def put_clients(client_id):
    client = Clients.get_by_id(client_id)
    if not client:
        return error_response('Client not found', 404)

    data = request.get_json(silent=True) or {}

    # R1: validar primero, asignar después
    errors = validate_client(data, current_client=client)
    if errors:
        return validation_error_response(errors)

    if data.get('document_type') is not None:
        client.document_type = str(data['document_type']).upper()
    if data.get('document_number') is not None:
        client.document_number = str(data['document_number']).strip()
    for field in ['name', 'email', 'address']:
        if data.get(field) is not None:
            setattr(client, field, data[field])
    if data.get('phone') is not None:
        client.phone = str(data['phone'])
    if data.get('active') is not None:
        client.active = data['active']
    client.update()
    return jsonify(client_to_json(client)), 200
