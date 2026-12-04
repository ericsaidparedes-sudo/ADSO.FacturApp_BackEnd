from flask import Blueprint, g, jsonify, request

from src.models.clients import Clients
from src.models.invoice_details import InvoiceDetails
from src.models.invoices import Invoices
from src.models.products import Products
from src.models.users import Role, Users
from src.utils.auth import role_required, token_required
from src.utils.responses import error_response, paginated_response, read_pagination, validation_error_response

# Blueprint versión 1: escucha las peticiones HTTP que llegan a /api/v1/invoices (remisiones)
invoices_bp = Blueprint('invoices_v1', __name__, url_prefix='/api/v1')


def invoice_to_json(invoice):
    return {
        'id': invoice.id,
        'client_id': invoice.client_id,
        'user_id': invoice.user_id,
        'date': invoice.date.isoformat(),
        'total': invoice.total,
        'completed': invoice.completed,
        'active': invoice.active,
    }


def state_error(invoice):
    """409 si la remisión ya no se puede modificar. El orden importa: primero 'cancelada', luego 'completada'."""
    if invoice.active == 0:
        return error_response('Invoice is cancelled and cannot be modified', 409)
    if invoice.completed:
        return error_response('Invoice is completed and cannot be modified', 409)
    return None


def validate_client_and_user(client_id, user_id, errors, required=True):
    """Valida el contratista y el usuario SELLER de una remisión (R3: llaves foráneas ANTES de guardar)."""
    if client_id is None:
        if required:
            errors['client_id'] = 'client_id is required'
    else:
        client = Clients.get_by_id(client_id)
        if not client:
            errors['client_id'] = 'client_id does not exist'
        elif client.active != 1:
            errors['client_id'] = 'client must be active'

    if user_id is None:
        if required:
            errors['user_id'] = 'user_id is required'
    else:
        seller = Users.get_by_id(user_id)
        if not seller:
            errors['user_id'] = 'user_id does not exist'
        elif seller.active != 1:
            errors['user_id'] = 'user must be active'
        elif seller.role != Role.SELLER.value:
            errors['user_id'] = 'user must have SELLER role'


# POST /api/v1/invoices → crear una remisión (ADMIN y SELLER)
@invoices_bp.route('/invoices', methods=['POST'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def post_invoices():
    data = request.get_json(silent=True) or {}
    client_id = data.get('client_id')
    user_id = data.get('user_id')
    # date, total, completed y active los pone el servidor: si llegan en el body se ignoran

    errors = {}
    validate_client_and_user(client_id, user_id, errors)

    # Un SELLER solo puede crear remisiones a su propio nombre
    if (g.current_user.role == Role.SELLER.value and user_id is not None
            and 'user_id' not in errors and user_id != g.current_user.id):
        errors['user_id'] = 'SELLER can only create invoices with their own user_id'

    if errors:
        return validation_error_response(errors)

    new_invoice = Invoices(client_id=client_id, user_id=user_id)
    new_invoice.save()
    return jsonify(invoice_to_json(new_invoice)), 201


# GET /api/v1/invoices?page=1&per_page=3 → listar remisiones (ADMIN y SELLER)
@invoices_bp.route('/invoices', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_invoices():
    page, per_page, errors = read_pagination(request)
    if errors:
        return validation_error_response(errors)
    invoices, total = Invoices.get_paginated(page, per_page)
    return paginated_response(invoices, invoice_to_json, page, per_page, total, 'invoices')


# GET /api/v1/invoices/<id> → una remisión (ADMIN y SELLER)
@invoices_bp.route('/invoices/<int:invoice_id>', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_invoice_by_id(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return error_response('Invoice not found', 404)
    return jsonify(invoice_to_json(invoice)), 200


# GET /api/v1/invoices/<id>/full → remisión COMPLETA: encabezado + contratista + vendedor + todos los repuestos
# (lo pidió el profesor en la clase del 10 de noviembre: "consulta dos entidades del sistema")
@invoices_bp.route('/invoices/<int:invoice_id>/full', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_full_invoice(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return error_response('Invoice not found', 404)

    client = Clients.get_by_id(invoice.client_id)
    seller = Users.get_by_id(invoice.user_id)
    details = []
    for detail in InvoiceDetails.get_by_invoice(invoice.id):
        product = Products.get_by_id(detail.product_id)
        details.append({
            'id': detail.id,
            'product_id': detail.product_id,
            'product_name': product.name if product else None,
            'quantity': detail.quantity,
            'unit_price': detail.unit_price,
            'subtotal': round(detail.quantity * detail.unit_price, 2),
        })

    response = invoice_to_json(invoice)
    response['client'] = {'id': client.id, 'document_type': client.document_type,
                          'document_number': client.document_number, 'name': client.name}
    response['seller'] = {'id': seller.id, 'name': seller.name, 'email': seller.email}
    response['details'] = details
    return jsonify(response), 200


# PUT /api/v1/invoices/<id> → cambiar el contratista o el vendedor de una remisión abierta (solo ADMIN)
@invoices_bp.route('/invoices/<int:invoice_id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def put_invoices(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return error_response('Invoice not found', 404)
    conflict = state_error(invoice)
    if conflict:
        return conflict

    data = request.get_json(silent=True) or {}
    client_id = data.get('client_id')
    user_id = data.get('user_id')

    # R1: validar primero, asignar después (los dos campos son opcionales)
    errors = {}
    validate_client_and_user(client_id, user_id, errors, required=False)
    if errors:
        return validation_error_response(errors)

    if client_id is not None:
        invoice.client_id = client_id
    if user_id is not None:
        invoice.user_id = user_id
    invoice.update()
    return jsonify(invoice_to_json(invoice)), 200


# PUT /api/v1/invoices/<id>/complete → marcar la remisión como completada (ADMIN y SELLER)
@invoices_bp.route('/invoices/<int:invoice_id>/complete', methods=['PUT'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def complete_invoice(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return error_response('Invoice not found', 404)
    if invoice.active == 0:
        return error_response('Invoice is cancelled and cannot be modified', 409)
    if invoice.completed:
        return error_response('Invoice is already completed', 409)
    if not InvoiceDetails.get_by_invoice(invoice.id):
        return error_response('Invoice has no details and cannot be completed', 409)

    invoice.completed = True
    invoice.update()
    return jsonify(invoice_to_json(invoice)), 200


# DELETE /api/v1/invoices/<id> → CANCELAR la remisión (solo ADMIN). No se borra: queda con active = 0
# y todos sus repuestos vuelven al stock.
@invoices_bp.route('/invoices/<int:invoice_id>', methods=['DELETE'])
@token_required
@role_required(Role.ADMIN)
def cancel_invoice(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return error_response('Invoice not found', 404)
    if invoice.active == 0:
        return error_response('Invoice is already cancelled', 409)

    # Se devuelve al stock la cantidad de cada repuesto (ciclo for) ...
    for detail in InvoiceDetails.get_by_invoice(invoice.id):
        product = Products.get_by_id(detail.product_id)
        product.stock = product.stock + detail.quantity
    invoice.active = 0
    # ... y se guarda todo con UN SOLO commit (R4). El total se conserva como registro.
    invoice.update()
    return jsonify(invoice_to_json(invoice)), 200
