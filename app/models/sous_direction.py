from app import db


class SousDirection(db.Model):

    __tablename__ = "sous_directions"

    id = db.Column(db.Integer, primary_key=True)

    nom_sous_direction = db.Column(
        db.String(255),
        nullable=False
    )

    direction_id = db.Column(
        db.Integer,
        db.ForeignKey("directions.id"),
        nullable=False
    )

    quota_conge = db.Column(
        db.Integer,
        default=1
    )

    direction = db.relationship(
        "Direction",
        backref="sous_directions"
    )

    def __repr__(self):
        return f"<SousDirection {self.nom_sous_direction}>"