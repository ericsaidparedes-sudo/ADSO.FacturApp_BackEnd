from sqlalchemy import Column, Float, ForeignKey, Integer

from src.models import Base, session


class InvoiceDetails(Base):
    """Detalle de la remisión: qué repuesto se entregó, cuántas unidades y a qué precio.

    El subtotal NO se guarda: se calcula al responder (quantity * unit_price).
    """

    __tablename__ = 'invoice_details'

    id = Column(Integer, primary_key=True)
    invoice_id = Column(Integer, ForeignKey('invoices.id'), nullable=False)
    product_id = Column(Integer, ForeignKey('products.id'), nullable=False)
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=False)   # precio del repuesto en el momento en que se agregó

    def __init__(self, invoice_id, product_id, quantity, unit_price):
        self.invoice_id = invoice_id
        self.product_id = product_id
        self.quantity = quantity
        self.unit_price = unit_price

    def __repr__(self):
        return (f"<InvoiceDetail(id={self.id}, invoice_id={self.invoice_id}, product_id={self.product_id}, "
                f"quantity={self.quantity}, unit_price={self.unit_price})>")

    # ---------- Consultas a la base de datos (solo el MODELO habla con la BD) ----------

    def get_by_id(detail_id):
        return session.query(InvoiceDetails).filter_by(id=detail_id).first()

    def get_by_invoice(invoice_id):
        """Todos los repuestos de una remisión (sin paginación)."""
        return (session.query(InvoiceDetails).filter_by(invoice_id=invoice_id)
                .order_by(InvoiceDetails.id).all())

    def get_by_invoice_and_product(invoice_id, product_id):
        """Busca si ese repuesto ya está en la remisión (para sumar la cantidad en vez de repetirlo)."""
        return session.query(InvoiceDetails).filter_by(invoice_id=invoice_id, product_id=product_id).first()

    def save(self):
        session.add(self)
        session.commit()

    def update(self):
        session.commit()

    def delete(self):
        """El detalle sí se borra de verdad (si el repuesto se vuelve a agregar, se crea uno nuevo)."""
        session.delete(self)
        session.commit()
