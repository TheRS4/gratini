from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from decimal import Decimal # Utiliser Decimal pour les prix/pourcentages


# ---------------------
# ADMINISTRATION (admin) 👤
# ---------------------
class AdminBase(BaseModel):
    nom: str
    hist_acces: Optional[str] = None
    hist_actions: Optional[str] = None

class AdminCreate(AdminBase):
    pass

class Admin(AdminBase):
    id_adm: int
    class Config:
        from_attributes = True

# ---------------------
# CLIENTS (Client) 🧑
# ---------------------
class ClientBase(BaseModel):
    nom: str
    prenom: Optional[str] = None
    tel: Optional[str] = None
    # email n'existe pas dans la DB SQL fournie, donc retiré.

class ClientCreate(ClientBase):
    pass

class Client(ClientBase):
    id_cli: int
    # Pour les vues complètes (lecture), on peut inclure les relations
    # reservations: List["Reservation"] = []
    # commandes: List["Commande"] = []
    class Config:
        from_attributes = True

# ---------------------
# TABLES DE RESTAURANT (table_restaurant) 🪑
# ---------------------
class TableRestaurantBase(BaseModel):
    etat: str = "Libre" # Valeur par défaut de la DB

class TableRestaurantCreate(TableRestaurantBase):
    n_table: int # La clé n_table est définie par l'utilisateur lors de la création de la table (pas IDENTITY)

class TableRestaurant(TableRestaurantBase):
    n_table: int
    class Config:
        from_attributes = True

class TableUpdate(BaseModel):
    etat: str

# ---------------------
# PLATS (plat) 🍽️
# ---------------------
class PlatBase(BaseModel):
    nom: str
    prix: Decimal # Utiliser Decimal pour précision
    description: Optional[str] = None
    promo_pourcentage: Optional[Decimal] = 0.00 # Valeur par défaut de la DB
    photo: Optional[str] = None

class PlatCreate(PlatBase):
    pass

class Plat(PlatBase):
    id_plat: int
    class Config:
        from_attributes = True

# ----------------------------------------------------
# LIGNE COMMANDE (ligne_commande) - Table d'Association 📜
# ----------------------------------------------------
class LigneCommandeBase(BaseModel):
    id_plat: int
    quantite: int

class LigneCommandeCreate(LigneCommandeBase):
    pass

class LigneCommande(LigneCommandeBase):
    id_commande: int
    # Relation (optionnelle) pour afficher le plat complet
    plat: Optional[Plat] = None
    class Config:
        from_attributes = True

# ---------------------
# COMMANDES (commande) 📝
# ---------------------
class CommandeBase(BaseModel):
    id_client: int
    n_table: int
    etat_commande: str = "En attente" # Valeur par défaut de la DB

class CommandeCreate(CommandeBase):
    # Utilise la LigneCommande pour capturer les plats ET les quantités lors de la création
    lignes_commande: List[LigneCommandeBase]

class Commande(CommandeBase):
    id_commande: int
    date_commande: datetime
    # Pour la lecture, on peut inclure les lignes de commande détaillées
    lignes_commande: List[LigneCommande] = []
    # Inclure le client (Relation)
    client: Optional["Client"] = None
    class Config:
        from_attributes = True

class CommandeUpdateEtat(BaseModel):
    etat_commande: str

# ---------------------
# PRÉPARATIONS (preparations) 👨‍🍳
# ---------------------
class PreparationBase(BaseModel):
    id_commande: int
    serv_etat: str = "En attente" # Valeur par défaut de la DB

class PreparationCreate(PreparationBase):
    # La création est basée sur une commande
    pass

class Preparation(PreparationBase):
    id_prep: int
    # Relation vers les plats de cette préparation
    preparation_plats: List["PreparationPlat"] = []
    class Config:
        from_attributes = True

# -----------------------------------------------------------------
# PRÉPARATION PLAT (preparation_plat) - Table d'Association Détaillée 📦
# -----------------------------------------------------------------
class PreparationPlatBase(BaseModel):
    id_plat: int
    quantite_commandee: int

class PreparationPlatCreate(PreparationPlatBase):
    pass

class PreparationPlat(PreparationPlatBase):
    id_prep: int
    # Relation (optionnelle) pour afficher le plat complet
    plat: Optional[Plat] = None
    class Config:
        from_attributes = True

# ---------------------
# RÉSERVATIONS (reservations) 📅
# ---------------------
class ReservationBase(BaseModel):
    id_client: int
    date_heure: datetime
    nombre_prs: int
    # n_table est NULLABLE dans la DB SQL
    n_table: Optional[int] = None

class ReservationCreate(ReservationBase):
    pass

class Reservation(ReservationBase):
    id_res: int
    # Inclure le client (Relation)
    client: Optional[Client] = None
    class Config:
        from_attributes = True

# Mise à jour des références cycliques si nécessaire (pour Client.reservations et Commande.client)
Client.model_rebuild()
Commande.model_rebuild()