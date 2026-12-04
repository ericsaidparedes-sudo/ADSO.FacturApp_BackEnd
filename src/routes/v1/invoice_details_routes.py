from flask import Blueprint, jsonify, request

from src.models.invoice_details import InvoiceDetails
from src.models.invoices import Invoices
from src.models.products import Products
from src.models.users import Role
from src.routes.v1.invoices_routes import state_error
from src.utils.auth import role_required, token_required
from src.utils.responses import error_response, is_number, validation_error_response

# Blueprint versión 1: repuestos de una remisión → /api/v1/invoices/<id>/details
invoice_details_bp = Blueprint('invoice_details_v1', __name__, url_prefix='/api/v1')


def detail_to_json(detail):
    return {
        'id': detail.id,
        'invoice_id': detail.invoice_id,
        'product_id': detail.product_id,
        'quantity': detail.quantity,
        'unit_price': detail.unit_price,
        'subtotal': round(detail.quantity * detail.unit_price, 2),   # se calcula, no se guarda
    }


def validate_quantity(quantity, errors):
    """R2: 'obligatorio' se revisa con `is None`; el 0 se evalúa con la regla 'mayor que 0'."""
    if quantity is None:
        errors['quantity'] = 'quantity is required'
    elif not is_number(quantity):
        errors['quantity'] = 'quantity must be a number'
    elif float(quantity) <= 0:
        errors['quantity'] = 'quantity must be greater than 0'


def find_invoice_and_detail(invoice_id, detail_id):
    """Busca la remisión (404), el detalle y que pertenezca a esa remisión (404), y su estado (409)."""
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return None, None, error_response('Invoice not found', 404)
    detail = InvoiceDetails.get_by_id(detail_id)
    if not detail or detail.invoice_id != invoice.id:
        return None, None, error_response('Invoice detail not found', 404)
    conflict = state_error(invoice)
    if conflict:
        return None, None, conflict
    return invoice, detail, None


# POST /api/v1/invoices/<id>/details → agregar un repuesto a la remisión (ADMIN y SELLER).
# Si el repuesto ya está, SUMA la cantidad. Descuenta del stock y suma al total.
@invoice_details_bp.route('/invoices/<int:invoice_id>/details', methods=['POST'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def post_invoice_details(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return error_response('Invoice not found', 404)
    conflict = state_error(invoice)
    if conflict:
        return conflict

    data = request.get_json(silent=True) or {}
    product_id = data.get('product_id')
    quantity = data.get('quantity')
    # unit_price NO se recibe: se toma del repuesto

    # R1: todas las validaciones van ANTES de modificar cualquier objeto
    errors = {}
    product = None
    if product_id is None:
        errors['product_id'] = 'product_id is required'
    else:
        product = Products.get_by_id(product_id)
        if not product:
            errors['product_id'] = 'product_id does not exist'
        elif product.active != 1:
            errors['product_id'] = 'product must be active'
    validate_quantity(quantity, errors)

    # El stock solo se revisa si el repuesto y la cantidad son válidos
    if not errors and float(quantity) > product.stock:
        errors['quantity'] = f'not enough stock, available: {product.stock}'

    if errors:
        return validation_error_response(errors)

    quantity = float(quantity)
    detail = InvoiceDetails.get_by_invoice_and_product(invoice.id, product.id)
    is_new = detail is None
    if is_new:
        detail = InvoiceDetails(invoice_id=invoice.id, product_id=product.id,
                                quantity=quantity, unit_price=product.price)
    else:
        detail.quantity = detail.quantity + quantity          # se suma; el unit_price original se conserva

    product.stock = product.stock - quantity                                  # descuenta del stock
    invoice.total = round(invoice.total + quantity * detail.unit_price, 2)    # suma al total

    # R4: detalle, stock y total quedan en UN SOLO commit
    if is_new:
        detail.save()
        return jsonify(detail_to_json(detail)), 201
    detail.update()
    return jsonify(detail_to_json(detail)), 200


# GET /api/v1/invoices/<id>/details → los repuestos de una remisión (ADMIN y SELLER, sin paginación)
@invoice_details_bp.route('/invoices/<int:invoice_id>/details', methods=['GET'])
@token_required
@role_required(Role.ADMIN, Role.SELLER)
def get_invoice_details(invoice_id):
    invoice = Invoices.get_by_id(invoice_id)
    if not invoice:
        return error_response('Invoice not found', 404)
    details = InvoiceDetails.get_by_invoice(invoice.id)
    return jsonify({
        'invoice_id': invoice.id,
        'total': invoice.total,
        'data': [detail_to_json(detail) for detail in details],
    }), 200


# PUT /api/v1/invoices/<id>/details/<detail_id> → cambiar la cantidad de un repuesto (solo ADMIN)
@invoice_details_bp.route('/invoices/<int:invoice_id>/details/<int:detail_id>', methods=['PUT'])
@token_required
@role_required(Role.ADMIN)
def put_invoice_details(invoice_id, detail_id):
    invoice, detail, error = find_invoice_and_detail(invoice_id, detail_id)
    if error:
        return error

    data = request.get_json(silent=True) or {}
    quantity = data.get('quantity')

    errors = {}
    validate_quantity(quantity, errors)
    product = Products.get_by_id(detail.product_id)
    if not errors:
        # difference es positiva si aumenta y negativa si disminuye: la misma fórmula sirve para ambos casos
        difference = float(quantity) - detail.quantity
        if difference > 0 and difference > product.stock:
            errors['quantity'] = f'not enough stock, available: {product.stock}'
    if errors:
        return validation_error_response(errors)

    product.stock = product.stock - difference
    invoice.total = round(invoice.total + difference * detail.unit_price, 2)
    detail.quantity = float(quantity)
    detail.update()      # R4: un solo commit
    return jsonify(detail_to_json(detail)), 200


# DELETE /api/v1/invoices/<id>/details/<detail_id> → quitar un repuesto de la remisión (solo ADMIN)
@invoice_details_bp.route('/invoices/<int:invoice_id>/details/<int:detail_id>', methods=['DELETE'])
@token_required
@role_required(Role.ADMIN)
def delete_invoice_details(invoice_id, detail_id):
    invoice, detail, error = find_invoice_and_detail(invoice_id, detail_id)
    if error:
        return error

    product = Products.get_by_id(detail.product_id)
    product.stock = product.stock + detail.quantity                                     # vuelve al stock
    invoice.total = round(invoice.total - detail.quantity * detail.unit_price, 2)       # se resta del total
    detail.delete()      # borra el detalle y hace el commit de todo junto
    return jsonify({'success': True, 'message': 'Invoice detail deleted'}), 200
