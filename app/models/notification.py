from app import db

class Notification(db.Model):

    __tablename__ = "notifications"

    id = db.Column(db.Integer, primary_key=True)

    utilisateur_id = db.Column(
        db.Integer,
        db.ForeignKey("utilisateurs.id"),
        nullable=False
    )

    message = db.Column(
        db.Text,
        nullable=False
    )

    lue = db.Column(
        db.Boolean,
        default=False
    )

    date_creation = db.Column(
        db.DateTime,
        server_default=db.func.now()
    )