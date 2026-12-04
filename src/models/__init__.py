import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import declarative_base, sessionmaker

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
engine = create_engine(url, echo=True)

# Sesión: mantiene la conexión viva para consultar y guardar datos
Session = sessionmaker(bind=engine)
session = Session()

# Clase base de la que heredan todos los modelos (cada modelo = una tabla)
Base = declarative_base()
