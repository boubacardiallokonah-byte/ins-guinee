from app import db

class Pointage(db.Model):

    __tablename__ = "pointages"

    id = db.Column(db.Integer, primary_key=True)

    utilisateur_id = db.Column(
        db.Integer,
        db.ForeignKey("utilisateurs.id"),
        nullable=False
    )

    date_pointage = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )

    type_pointage = db.Column(
        db.String(20),
        nullable=False
    )