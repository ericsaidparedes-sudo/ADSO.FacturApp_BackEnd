from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, func

from src.models import Base, session


class Invoices(Base):
    """Remisiones (facturas): la entrega de repuestos a un contratista, registrada por la oficina (SELLER).

    Estados:
      - Abierta    (completed = False, active = 1): se pueden agregar, cambiar y quitar repuestos.
      - Completada (completed = True): ya no se puede cambiar; solo se puede cancelar.
      - Cancelada  (active = 0): no admite cambios. El registro NO se borra (borrado lógico).
    """

    __tablename__ = 'invoices'

    id = Column(Integer, primary_key=True)
    client_id = Column(Integer, ForeignKey('clients.id'), nullable=False)   # contratista que recibe
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)       # usuario SELLER que la registra
    date = Column(DateTime, nullable=False)                                 # la pone el servidor
    total = Column(Float, default=0)                                        # se recalcula con cada cambio del detalle
    completed = Column(Boolean, default=False)
    active = Column(Integer, default=1)                                     # 1 activa, 0 cancelada

    def __init__(self, client_id, user_id):
        # Los demás campos los asigna el servidor, nunca el usuario
        self.client_id = client_id
        self.user_id = user_id
        self.date = datetime.now()
        self.total = 0
        self.completed = False
        self.active = 1

    def __repr__(self):
        return (f"<Invoice(id={self.id}, client_id={self.client_id}, user_id={self.user_id}, "
                f"total={self.total}, completed={self.completed}, active={self.active})>")

    # ---------- Consultas a la base de datos (solo el MODELO habla con la BD) ----------

    def get_paginated(page, per_page):
        total_invoices = session.query(func.count(Invoices.id)).scalar()
        invoices = (session.query(Invoices).order_by(Invoices.id)
                    .offset((page - 1) * per_page).limit(per_page).all())
        return invoices, total_invoices

    def get_by_id(invoice_id):
        return session.query(Invoices).filter_by(id=invoice_id).first()

    def save(self):
        session.add(self)
        session.commit()

    def update(self):
        session.commit()
