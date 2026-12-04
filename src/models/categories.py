from sqlalchemy import Column, Integer, String, func

from src.models import Base, session


class Categories(Base):
    """Categorías de repuestos (compresores, válvulas, motores de ventilador...)."""

    __tablename__ = 'categories'

    id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False)    # no puede haber dos categorías con el mismo nombre
    description = Column(String(255), nullable=True)
    active = Column(Integer, default=1)                         # 1 activa, 0 inactiva

    def __init__(self, name, description=None):
        self.name = name
        self.description = description

    def __repr__(self):
        return f"<Category(id={self.id}, name='{self.name}', description='{self.description}', active={self.active})>"

    # ---------- Consultas a la base de datos (solo el MODELO habla con la BD) ----------

    def get_paginated(page, per_page):
        total_categories = session.query(func.count(Categories.id)).scalar()
        categories = (session.query(Categories).order_by(Categories.id)
                      .offset((page - 1) * per_page).limit(per_page).all())
        return categories, total_categories

    def get_by_id(category_id):
        return session.query(Categories).filter_by(id=category_id).first()

    def get_by_name(name):
        return session.query(Categories).filter_by(name=name).first()

    def save(self):
        session.add(self)
        session.commit()

    def update(self):
        session.commit()
