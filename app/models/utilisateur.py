from flask_login import UserMixin
from app import db


class Utilisateur(UserMixin, db.Model):

    __tablename__ = "utilisateurs"

    id = db.Column(db.Integer, primary_key=True)

    nom = db.Column(db.String(100), nullable=False)
    prenom = db.Column(db.String(100), nullable=False)

    email = db.Column(db.String(150), unique=True, nullable=False)

    telephone = db.Column(db.String(20))

    # FONCTIONNAIRE ou CONTRACTUEL
    type_agent = db.Column(db.String(20), nullable=False)

    # Obligatoire uniquement pour les fonctionnaires
    matricule = db.Column(db.String(50), unique=True)

    # AGENT - CHEF - DIRECTEUR - DRH - ADMIN
    role = db.Column(db.String(30), nullable=False, default="AGENT")

    mot_de_passe = db.Column(db.String(255), nullable=False)

    actif = db.Column(db.Boolean, default=True)

    date_creation = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    doit_changer_mdp = db.Column(db.Boolean, default=False)
    token_reset = db.Column(db.String(200), nullable=True)
    token_expiration = db.Column(db.DateTime, nullable=True)

    # ==========================
    # CLÉS ÉTRANGÈRES
    # ==========================

    direction_id = db.Column(
        db.Integer,
        db.ForeignKey("directions.id")
    )

    sous_direction_id = db.Column(
        db.Integer,
        db.ForeignKey("sous_directions.id")
    )

    superieur_id = db.Column(
        db.Integer,
        db.ForeignKey("utilisateurs.id")
    )

    # ==========================
    # RELATIONS
    # ==========================

    direction = db.relationship(
        "Direction",
        backref="utilisateurs"
    )

    sous_direction = db.relationship(
        "SousDirection",
        backref="utilisateurs"
    )

    superieur = db.relationship(
        "Utilisateur",
        remote_side=[id]
    )

    conges = db.relationship(
        "Conge",
        backref="utilisateur",
        lazy=True
    )

    absences = db.relationship(
        "Absence",
        backref="utilisateur",
        lazy=True
    )

    pointages = db.relationship(
        "Pointage",
        backref="utilisateur",
        lazy=True
    )

    notifications = db.relationship(
        "Notification",
        backref="utilisateur",
        lazy=True
    )

    def get_full_name(self):
        return f"{self.prenom} {self.nom}"

    def est_admin(self):
        return self.role == "ADMIN"

    def est_drh(self):
        return self.role == "DRH"

    def est_directeur(self):
        return self.role == "DIRECTEUR"

    def est_chef(self):
        return self.role == "CHEF"

    def est_agent(self):
        return self.role == "AGENT"

    def __repr__(self):
        return f"<Utilisateur {self.nom} {self.prenom}>"