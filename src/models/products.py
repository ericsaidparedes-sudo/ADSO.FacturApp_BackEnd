from sqlalchemy import Column, Float, ForeignKey, Integer, String, func

from src.models import Base, session


class Products(Base):
    """Repuestos de refrigeración (compresor 1/4 HP, válvula de expansión, motor de ventilador...)."""

    __tablename__ = 'products'

    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False)    # no puede haber dos repuestos con el mismo nombre
    description = Column(String(255), nullable=True)
    price = Column(Float, nullable=False)                       # precio unitario en pesos
    stock = Column(Float, default=0)                            # cantidad en bodega (puede ser metros o litros)
    category_id = Column(Integer, ForeignKey('categories.id'), nullable=False)  # llave foránea → categories
    active = Column(Integer, default=1)                         # 1 activo, 0 inactivo

    def __init__(self, name, price, category_id, description=None, stock=0):
        self.name = name
        self.description = description
        self.price = price
        self.stock = stock
        self.category_id = category_id

    def __repr__(self):
        return (f"<Product(id={self.id}, name='{self.name}', price={self.price}, stock={self.stock}, "
                f"category_id={self.category_id}, active={self.active})>")

    # ---------- Consultas a la base de datos (solo el MODELO habla con la BD) ----------

    # No existe un get() que traiga todo: con miles de repuestos tumbaría el sistema (clase 7)
    def get_paginated(page, per_page):
        total_products = session.query(func.count(Products.id)).scalar()   # cuenta solo los ids
        products = (session.query(Products).order_by(Products.id)
                    .offset((page - 1) * per_page).limit(per_page).all())
        return products, total_products

    def get_by_id(product_id):
        return session.query(Products).filter_by(id=product_id).first()

    def get_by_name(name):
        return session.query(Products).filter_by(name=name).first()

    def save(self):
        session.add(self)
        session.commit()

    def update(self):
        session.commit()
