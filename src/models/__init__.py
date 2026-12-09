import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, scoped_session, sessionmaker

# Lee los datos de conexión del archivo .env (así la contraseña no queda en GitHub)
load_dotenv()

# Cadena de conexión: mysql+pymysql://usuario:contraseña@servidor:puerto/base_de_datos
url = URL.create(
    "mysql+pymysql",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT", 3306)),
    database=os.getenv("DB_NAME"),
    query={"charset": "utf8mb4"},
)

# Motor de conexión (echo=True muestra en la consola el SQL que se ejecuta)
# pool_pre_ping: antes de usar una conexión comprueba que MySQL no la haya cerrado por inactividad
# pool_recycle: renueva cada conexión después de 1 hora (MySQL cierra las inactivas a las 8 horas)
engine = create_engine(url, echo=True, pool_pre_ping=True, pool_recycle=3600)

# Sesión: una por cada hilo (petición), para que dos peticiones simultáneas
# no compartan la misma conexión (eso causa "Packet sequence number wrong")
Session = sessionmaker(bind=engine)
session = scoped_session(Session)

# Clase base de la que heredan todos los modelos (cada modelo = una tabla)
Base = declarative_base()
