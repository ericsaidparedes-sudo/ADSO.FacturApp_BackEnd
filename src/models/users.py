import enum

from sqlalchemy import Column, Integer, String, func
from werkzeug.security import check_password_hash, generate_password_hash

from src.models import Base, session


class Role(str, enum.Enum):
    """Roles del sistema (enumerable: solo pueden existir estos valores)."""

    ADMIN = 'ADMIN'        # administrador: gestiona repuestos, categorías, contratistas y usuarios
    SELLER = 'SELLER'      # oficina: crea las solicitudes/remisiones de entrega a los contratistas
    PENDING = 'PENDING'    # usuario recién registrado: no puede hacer nada hasta que un ADMIN le asigne un rol


class Users(Base):
    """Usuarios que entran al sistema (el email es el nombre de usuario)."""

    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)        # se guarda el HASH, nunca la contraseña
    name = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)                   # 'PENDING', 'SELLER' o 'ADMIN'
    active = Column(Integer, default=1)                         # 1 activo, 0 inactivo

    def __init__(self, email, password, name, role=Role.PENDING.value):
        # Se guarda el texto del rol (Role.PENDING.value), no el enum
        self.email = email
        self.password_hash = generate_password_hash(password)   # encriptación de una sola vía
        self.name = name
        self.role = role

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', role='{self.role}', active={self.active})>"

    # ---------- Consultas a la base de datos (solo el MODELO habla con la BD) ----------

    def get_paginated(page, per_page):
        total_users = session.query(func.count(Users.id)).scalar()
        users = session.query(Users).order_by(Users.id).offset((page - 1) * per_page).limit(per_page).all()
        return users, total_users

    def get_by_id(user_id):
        return session.query(Users).filter_by(id=user_id).first()

    def get_by_email(email):
        return session.query(Users).filter_by(email=email).first()

    def check_password(self, password):
        """Encripta la contraseña recibida y la compara con el hash guardado."""
        return check_password_hash(self.password_hash, password)

    def save(self):
        session.add(self)
        session.commit()

    def update(self):
        session.commit()
