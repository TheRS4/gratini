from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from sqlalchemy import cast, Date, desc,select
import schemas; import models
import jwt
from fastapi.middleware.cors import CORSMiddleware

# Importer les modèles et la fonction de session depuis le fichier de modèles corrigé
# L'importation doit correspondre à ce que vous avez configuré (ici, je suppose 'models')
from models import (
    SessionLocal, init_db, get_db,
    Plat, Client, Commande, Reservations, TableRestaurant, LigneCommande
)
 # Assurez-vous que schemas.py est la version complète et corrigée

app = FastAPI(title="Gratini API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://192.168.2.140:5173"], # L'adresse de votre React
    allow_credentials=True,
    allow_methods=["*"], # Autoriser GET, POST, PUT, DELETE...
    allow_headers=["*"],
)
# ============================================================
#                          PLATS (Plat)
# ============================================================

# Utilisation des noms de colonnes réels: id_plat, nom, prix, description
@app.post("/plats", response_model=schemas.Plat)
def create_plat(data: schemas.PlatCreate, db: Session = Depends(get_db)):
    plat = Plat(
        nom=data.nom,
        prix=data.prix,
        description=data.description,
        promo_pourcentage=data.promo_pourcentage # Ajouté si le schéma Pydantic l'a
    )
    db.add(plat)
    db.commit()
    db.refresh(plat)
    return plat

@app.get("/plats", response_model=list[schemas.Plat])
def get_plats(db: Session = Depends(get_db)):
    return db.query(Plat).all()

@app.get("/plats/{id_plat}", response_model=schemas.Plat)
def get_plat(id_plat: int, db: Session = Depends(get_db)):
    # Utilisation du nom de colonne réel: id_plat
    plat = db.query(Plat).filter(Plat.id_plat == id_plat).first()
    if not plat:
        raise HTTPException(404, "Plat non trouvé")
    return plat

# ... (les endpoints PUT et DELETE Plat doivent être ajustés de la même manière) ...


# ============================================================
#                          CLIENTS (Client)
# ============================================================

# Utilisation des noms de colonnes réels: id_cli, nom, prenom, tel
@app.post("/clients", response_model=schemas.Client)
def create_client(data: schemas.ClientCreate, db: Session = Depends(get_db)):
    # Mapping des champs : nom, prenom, tel
    client = Client(
        nom=data.nom,
        prenom=data.prenom,
        tel=data.tel
    )
    db.add(client)
    db.commit()
    db.refresh(client)
    return client

@app.get("/clients", response_model=list[schemas.Client])
def get_clients(db: Session = Depends(get_db)):
    return db.query(Client).all()

@app.get("/clients/{id_cli}", response_model=schemas.Client)
def get_client(id_cli: int, db: Session = Depends(get_db)):
    # Utilisation du nom de colonne réel: id_cli
    client = db.query(Client).filter(Client.id_cli == id_cli).first()
    if not client:
        raise HTTPException(404, "Client non trouvé")
    return client

# ... (les endpoints PUT et DELETE Client doivent être ajustés de la même manière) ...


# ============================================================
#                          COMMANDES (Commande)
# ============================================================

@app.post("/commandes", response_model=schemas.Commande)
def create_commande(data: schemas.CommandeCreate, db: Session = Depends(get_db)):
    # 1. Vérification Client et Table (bonne pratique)
    client = db.query(Client).filter(Client.id_cli == data.id_client).first()
    if not client:
        raise HTTPException(404, detail=f"Client avec id {data.id_client} non trouvé.")

    table = db.query(TableRestaurant).filter(TableRestaurant.n_table == data.n_table).first()
    if not table:
        raise HTTPException(404, detail=f"Table numéro {data.n_table} non trouvée.")
    table.etat="Occupe"

    # 2. Création de la Commande principale
    commande = Commande(
        id_client=data.id_client,
        n_table=data.n_table,
        etat_commande=data.etat_commande,
        date_commande=datetime.now() # Utiliser datetime.now() ou func.now() si non auto-géré
    )
    db.add(commande)
    db.flush() # Assure que l'ID de la commande est généré

    # 3. Création des Lignes de Commande (Association Many-to-Many)
    for ligne_data in data.lignes_commande:
        plat = db.query(Plat).filter(Plat.id_plat == ligne_data.id_plat).first()
        if not plat:
            raise HTTPException(404, detail=f"Plat avec id {ligne_data.id_plat} non trouvé.")

        ligne = LigneCommande(
            id_commande=commande.id_commande,
            id_plat=ligne_data.id_plat,
            quantite=ligne_data.quantite
        )
        db.add(ligne)

    db.commit()
    db.refresh(commande)
    return commande

@app.get("/commandes", response_model=list[schemas.Commande])
def get_commandes(db: Session = Depends(get_db)):
    # Jointure pour charger les lignes de commande si Commande inclut 'lignes_commande' dans Pydantic
    return db.query(Commande).all()

@app.get("/commandes/{id_commande}", response_model=schemas.Commande)
def get_commande(id_commande: int, db: Session = Depends(get_db)):
    commande = db.query(Commande).filter(Commande.id_commande == id_commande).first()
    if not commande:
        raise HTTPException(404, "Commande non trouvée")
    return commande

@app.put("/commandes/{id_commande}/etat")
def update_commande_etat(id_commande: int, update: schemas.CommandeUpdateEtat, db: Session = Depends(get_db)):
    commande = db.query(models.Commande).filter(models.Commande.id_commande == id_commande).first()
    if not commande:
        raise HTTPException(status_code=404, detail="Commande introuvable")
    commande.etat_commande = update.etat_commande
    db.commit()
    db.refresh(commande)
    return commande

# ============================================================
#                       RÉSERVATIONS (Reservations)
# ============================================================

# Utilisation des noms de colonnes réels: id_res, id_client, n_table, date_heure, nombre_prs
@app.post("/reservations", response_model=schemas.Reservation)
def create_reservation(data: schemas.ReservationCreate, db: Session = Depends(get_db)):
    reservation = Reservations(
        id_client=data.id_client,
        date_heure=data.date_heure,
        nombre_prs=data.nombre_prs,
        n_table=data.n_table # Peut être None si la table n'est pas encore attribuée
    )
    db.add(reservation)
    db.commit()
    db.refresh(reservation)
    return reservation

@app.get("/reservations", response_model=list[schemas.Reservation])
def get_reservations(db: Session = Depends(get_db)):
    # Utilisation du nom de classe réel: Reservations
    return db.query(Reservations).all()

@app.get("/reservations/{id_res}", response_model=schemas.Reservation)
def get_reservation(id_res: int, db: Session = Depends(get_db)):
    reservation = db.query(Reservations).filter(Reservations.id_res == id_res).first()
    if not reservation:
        raise HTTPException(404, "Réservation non trouvée")
    return reservation

# ============================================================
#                       TABLES (Table_Restaurant)
# ============================================================
# 1. Récupérer TOUTES les tables
@app.get("/tables")
def get_all_tables(db: Session = Depends(get_db)):
    return db.query(models.TableRestaurant).all()

@app.put("/tables/{n_table}", response_model=schemas.TableRestaurant)
def update_table_status(n_table: int, table_update: schemas.TableUpdate, db: Session = Depends(get_db)):
    # 1. On cherche la table dans la BDD
    table = db.query(models.TableRestaurant).filter(models.TableRestaurant.n_table == n_table).first()
    # 2. Si elle n'existe pas, erreur 404
    if not table:
        raise HTTPException(status_code=404, detail=f"Table numéro {n_table} non trouvée")
    # 3. On met à jour l'état (Libre <-> Occupée)
    table.etat = table_update.etat
    # 4. On sauvegarde les changements
    db.commit()
    db.refresh(table)
    return table

# 2. Récupérer UNIQUEMENT les tables libres (pour le select du client)
@app.get("/freetables")
def get_free_tables(db: Session = Depends(get_db)):
    # On filtre sur l'état 'Libre' défini dans votre script SQL
    tables = db.query(models.TableRestaurant).filter(models.TableRestaurant.etat == "Libre").all()
    return tables


@app.get("/tables/available")
def get_available_tables(date: str, db: Session = Depends(get_db)):
    """
    Récupère les tables TableRestaurant non réservées pour la date donnée.
    Format date attendu : "YYYY-MM-DD"
    """
    # 1. Identifier les tables déjà réservées ce jour-là
    # On regarde dans la table 'Reservations' (modèle lié)
    reserved_subquery = select(models.Reservations.n_table).where(
        cast(models.Reservations.date_heure, Date) == date
    )
    reserved_ids = db.execute(reserved_subquery).scalars().all()

    # 2. Sélectionner les tables disponibles dans TableRestaurant
    query = select(models.TableRestaurant)
    if reserved_ids:
        query = query.where(models.TableRestaurant.n_table.notin_(reserved_ids))
    # Optionnel : Si tu veux exclure les tables qui sont "Hors service" via la colonne 'etat'
    # query = query.where(models.TableRestaurant.etat != "Hors service")
    available_tables = db.execute(query).scalars().all()
    # 3. Formater la réponse pour le Frontend
    response = []
    for table in available_tables:
        # LOGIQUE PROVISOIRE : Comme ta BDD n'a pas de colonne 'places',
        # on simule la capacité selon le numéro de table pour l'affichage.
        # Table 1, 2 = 2 places. Table 3 = 6 places (VIP). Reste = 4 places.
        places = 4
        if table.n_table % 3 == 0:
            places = 6
        elif table.n_table % 2 != 0:  # Impair non divisible par 3 (ex: 1, 5, 7)
            places = 2

        response.append({
            "id": table.n_table,
            "label": f"Table {table.n_table} ({places} places)"
        })

    return response

# ============================================================
#                       ADMIN FUNCTIONS (admin)
# ============================================================

@app.get("/dashboard/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    # 1. Compter les tables libres
    # On suppose que l'état est 'Libre' ou 'Occupée'
    tables_libres = db.query(models.TableRestaurant).filter(models.TableRestaurant.etat == "Libre").count()
    total_tables = db.query(models.TableRestaurant).count()

    # 2. Commandes en cours (Celles qui ne sont ni 'Terminée' ni 'Payée')
    # On charge aussi le client et la table liée pour l'affichage
    commandes_actives = db.query(models.Commande) \
        .filter(models.Commande.etat_commande.notin_(["Terminée", "Payée"])) \
        .order_by(desc(models.Commande.date_commande)) \
        .all()

    # 3. Chiffre d'affaires estimé du jour (Bonus)
    # On additionne les prix des plats des commandes d'aujourd'hui
    # Note : C'est une requête un peu complexe, on fait simple pour l'instant :
    reservations_jour = db.query(models.Reservations).filter(
        cast(models.Reservations.date_heure, Date) == date.today()
    ).count()

    return {
        "tables_libres": tables_libres,
        "total_tables": total_tables,
        "nb_commandes_actives": len(commandes_actives),
        "nb_reservations_jour": reservations_jour,
        # On renvoie la liste détaillée pour l'afficher dans un tableau
        "commandes_detailles": [
            {
                "id": c.id_commande,
                "heure": c.date_commande,
                "table": c.n_table,
                "etat": c.etat_commande,
                # Attention : Assure-toi que tes relations SQLAlchemy (relationship) sont bien faites dans models.py
                # Sinon il faudra faire des jointures manuelles.
                "client": c.id_client
            }
            for c in commandes_actives
        ]
    }

# --- CONFIGURATION JWT ---
SECRET_KEY = "I_AM_GRATINI"
ALGORITHM = "HS256"

# 1. Route pour s'authentifier (GET comme demandé)
@app.get("/admin/login")
def admin_login(password: str):
    if password == "gradmin2025":
        # Création du token valide 24h
        payload = {
            "sub": "admin",
            "exp": datetime.utcnow() + timedelta(hours=24)
        }
        token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
        return {"access_token": token}
    else:
        raise HTTPException(status_code=401, detail="Mot de passe incorrect")

# 2. Route pour vérifier le token
@app.get("/admin/verify")
def verify_admin_token(token: str):
    try:
        # On tente de décoder le token
        jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"status": "valid"}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expiré")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalide")