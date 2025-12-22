from sqlalchemy import Column, Integer, String, Text, DateTime, DECIMAL, ForeignKey
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.sql import func
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# ----------------------------------------------------------
# CONFIGURATION DE LA BASE DE DONNÉES
# ----------------------------------------------------------

# Assurez-vous que cette URL correspond à votre installation SQL Server
DATABASE_URL = (
    "mssql+pyodbc://localhost/gratini"
    "?driver=ODBC+Driver+17+for+SQL+Server"
    "&trusted_connection=yes"
    "&Encrypt=yes"
    "&TrustServerCertificate=yes"
)

# Initialisation de la Base
engine = create_engine(DATABASE_URL, echo=False)  # 'echo=False' pour moins de logs
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


# Fonction pour obtenir la session de DB
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ----------------------------------------------------------
# DÉFINITION DES MODÈLES SQLALCHEMY (models.py)
# ----------------------------------------------------------

# ─────────────────────────────
# ADMIN (admin)
# ─────────────────────────────
class Admin(Base):
    __tablename__ = "admin"

    id_adm = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), nullable=False)
    hist_acces = Column(Text)
    hist_actions = Column(Text)


# ─────────────────────────────
# CLIENT (Client)
# ─────────────────────────────
class Client(Base):
    __tablename__ = "Client"  # Respect du nom 'Client' (Majuscule)

    id_cli = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), nullable=False)
    prenom = Column(String(100))
    tel = Column(String(20))

    commandes = relationship("Commande", back_populates="client")
    reservations = relationship("Reservations", back_populates="client")


# ─────────────────────────────
# TABLES DE RESTAURANT (table_restaurant)
# ─────────────────────────────
class TableRestaurant(Base):
    __tablename__ = "table_restaurant"

    n_table = Column(Integer, primary_key=True)
    etat = Column(String(50), default="Libre")

    commandes = relationship("Commande", back_populates="table_restaurant")
    reservations = relationship("Reservations", back_populates="table_restaurant")


# ─────────────────────────────
# PLATS (plat)
# ─────────────────────────────
class Plat(Base):
    __tablename__ = "plat"

    id_plat = Column(Integer, primary_key=True, index=True)
    nom = Column(String(100), nullable=False)
    description = Column(Text)
    prix = Column(DECIMAL(10, 2), nullable=False)
    promo_pourcentage = Column(DECIMAL(5, 2), default=0.00)
    photo = Column(String(255), nullable=True)

    # Lié à Commande via LigneCommande (table d'association)
    lignes_commande = relationship("LigneCommande", back_populates="plat")
    # Lié à Preparations via PreparationPlat (table d'association)
    preparation_assoc = relationship("PreparationPlat", back_populates="plat")


# ─────────────────────────────
# COMMANDES (commande)
# ─────────────────────────────
class Commande(Base):
    __tablename__ = "commande"

    id_commande = Column(Integer, primary_key=True, index=True)
    id_client = Column(Integer, ForeignKey("Client.id_cli"), nullable=False)
    n_table = Column(Integer, ForeignKey("table_restaurant.n_table"), nullable=False)
    date_commande = Column(DateTime, nullable=False, default=func.now())
    etat_commande = Column(String(50), default="En attente")

    client = relationship("Client", back_populates="commandes")
    table_restaurant = relationship("TableRestaurant", back_populates="commandes")

    # Relation vers la table d'association (LigneCommande)
    lignes_commande = relationship("LigneCommande", back_populates="commande", cascade="all, delete")

    # Relation vers la table de préparation (One-to-One ou One-to-Many)
    preparations = relationship("Preparations", back_populates="commande", uselist=False, cascade="all, delete")


# ─────────────────────────────
# LIGNES DE COMMANDE (ligne_commande) - Association Plat-Commande
# ─────────────────────────────
class LigneCommande(Base):
    __tablename__ = "ligne_commande"

    # Clés étrangères composant la clé primaire composite
    id_commande = Column(Integer, ForeignKey("commande.id_commande", ondelete="CASCADE"), primary_key=True)
    id_plat = Column(Integer, ForeignKey("plat.id_plat"), primary_key=True)
    quantite = Column(Integer, nullable=False)

    commande = relationship("Commande", back_populates="lignes_commande")
    plat = relationship("Plat", back_populates="lignes_commande")


# ─────────────────────────────
# PREPARATIONS (preparations)
# ─────────────────────────────
class Preparations(Base):
    __tablename__ = "preparations"

    id_prep = Column(Integer, primary_key=True)
    id_commande = Column(Integer, ForeignKey("commande.id_commande"), nullable=False)
    serv_etat = Column(String(50), default="En attente")

    commande = relationship("Commande", back_populates="preparations")
    # Relation vers la table d'association (PreparationPlat)
    plats_prepares = relationship("PreparationPlat", back_populates="preparation", cascade="all, delete")


# ─────────────────────────────
# PREPARATION - PLAT (preparation_plat) - Association Plat-Préparation
# ─────────────────────────────
class PreparationPlat(Base):
    __tablename__ = "preparation_plat"

    id_prep = Column(Integer, ForeignKey("preparations.id_prep", ondelete="CASCADE"), primary_key=True)
    id_plat = Column(Integer, ForeignKey("plat.id_plat"), primary_key=True)
    quantite_commandee = Column(Integer, nullable=False)

    preparation = relationship("Preparations", back_populates="plats_prepares")
    plat = relationship("Plat", back_populates="preparation_assoc")


# ─────────────────────────────
# RÉSERVATIONS (reservations)
# ─────────────────────────────
class Reservations(Base):
    __tablename__ = "reservations"

    id_res = Column(Integer, primary_key=True)
    id_client = Column(Integer, ForeignKey("Client.id_cli"), nullable=False)
    # n_table est NULLABLE, avec ON DELETE SET NULL
    n_table = Column(Integer, ForeignKey("table_restaurant.n_table", ondelete="SET NULL"), nullable=True)
    date_heure = Column(DateTime, nullable=False)
    nombre_prs = Column(Integer, nullable=False)

    client = relationship("Client", back_populates="reservations")
    table_restaurant = relationship("TableRestaurant", back_populates="reservations")


# ----------------------------------------------------------
# CRÉATION DES TABLES
# ----------------------------------------------------------
def init_db():
    # Crée toutes les tables si elles n'existent pas
    Base.metadata.create_all(bind=engine)