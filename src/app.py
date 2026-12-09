import os

from flask import Flask, jsonify

from src.models import Base, engine, session
# Se importan TODOS los modelos para que create_all() cree sus tablas
from src.models.categories import Categories  # noqa: F401
from src.models.clients import Clients  # noqa: F401
from src.models.invoice_details import InvoiceDetails  # noqa: F401
from src.models.invoices import Invoices  # noqa: F401
from src.models.products import Products  # noqa: F401
from src.models.users import Users  # noqa: F401
from src.routes import register_routes

app = Flask(__name__)

# Llave para firmar los tokens JWT. Se lee del .env para que no quede en GitHub
app.config['JWT_SECRET_KEY'] = os.getenv('JWT_SECRET_KEY')

# Registra todas las rutas (están en src/routes/__init__.py)
register_routes(app)

# Crea en MySQL las tablas de los modelos que no existan todavía (Code First)
Base.metadata.create_all(engine)


# Al terminar CADA petición se cierra la sesión de la base de datos.
# Así la siguiente petición lee los datos actualizados (por ejemplo, un rol cambiado en phpMyAdmin)
# y ningún cambio a medias de una petición fallida queda pendiente para la siguiente.
@app.teardown_appcontext
def close_session(exception=None):
    session.remove()


# Health check: sirve para saber si la API está funcionando
@app.route('/')
def health():
    return jsonify({'success': True, 'message': 'API is running'}), 200


if __name__ == '__main__':
    app.run(debug=True)
