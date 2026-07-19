from app import db


class Direction(db.Model):

    __tablename__ = "directions"

    id = db.Column(
        db.Integer,
        primary_key=True
    )

    code_direction = db.Column(
        db.String(20),
        unique=True,
        nullable=False
    )

    nom_direction = db.Column(
        db.String(200),
        nullable=False,
        unique=True
    )

    def __repr__(self):
        return f"<Direction {self.nom_direction}>"