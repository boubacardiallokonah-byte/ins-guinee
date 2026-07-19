from app import db


class Conge(db.Model):

    __tablename__ = "conges"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    utilisateur_id = db.Column(
        db.Integer,
        db.ForeignKey("utilisateurs.id"),
        nullable=False
    )

    date_debut = db.Column(
        db.Date,
        nullable=False
    )

    date_fin = db.Column(
        db.Date,
        nullable=False
    )

    motif = db.Column(
        db.Text,
        nullable=False
    )

    statut = db.Column(
        db.String(30),
        default="EN_ATTENTE"
    )

    date_demande = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    # Validation hiérarchique

    valide_chef = db.Column(
        db.Boolean,
        default=False
    )

    valide_directeur = db.Column(
        db.Boolean,
        default=False
    )

    valide_drh = db.Column(
        db.Boolean,
        default=False
    )

    def __repr__(self):
        return (
            f"<Conge {self.id} - "
            f"{self.utilisateur.prenom} "
            f"{self.utilisateur.nom}>"
        )