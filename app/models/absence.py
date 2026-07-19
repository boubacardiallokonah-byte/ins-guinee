from app import db

class Absence(db.Model):

    __tablename__ = "absences"

    id = db.Column(db.Integer, primary_key=True)

    utilisateur_id = db.Column(
        db.Integer,
        db.ForeignKey("utilisateurs.id"),
        nullable=False
    )

    date_absence = db.Column(
        db.Date,
        nullable=False
    )

    motif = db.Column(db.Text)

    justifiee = db.Column(
        db.Boolean,
        default=False
    )