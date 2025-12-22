# database.py

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base, get_db # Assurez-vous que le .models fonctionne

# Cette configuration doit être identique à models.py
DATABASE_URL = (
    "mssql+pyodbc://localhost/gratini"
    "?driver=ODBC+Driver+17+for+SQL+Server"
    "&trusted_connection=yes"
    "&Encrypt=yes"
    "&TrustServerCertificate=yes"
)

engine = create_engine(DATABASE_URL, echo=False)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

# Si vous gardez la fonction get_db dans models.py, ce fichier peut rester vide
# ou être utilisé pour l'initialisation.

def init_db():
    # Crée toutes les tables si elles n'existent pas
    Base.metadata.create_all(bind=engine)

# Note: Il est recommandé d'importer get_db et les modèles directement depuis models.py
# dans votre fichier d'API (app.py) pour éviter la confusion.