from flask import Flask, redirect
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail

db = SQLAlchemy()
login_manager = LoginManager()
mail = Mail()


def create_app():

    app = Flask(__name__)

    # ==========================
    # Configuration générale
    # ==========================

    app.config["SECRET_KEY"] = "INS_GUINEE_2026"

import os

    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
        "DATABASE_URL",
        "postgresql://postgres:BNene2332@localhost:5432/ins_guinee"
    )
        app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    # ==========================
    # Configuration Mail
    # ==========================

    app.config["MAIL_SERVER"] = "smtp.gmail.com"
    app.config["MAIL_PORT"] = 587
    app.config["MAIL_USE_TLS"] = True
    app.config["MAIL_USE_SSL"] = False

    app.config["MAIL_USERNAME"] = "boubacardiallokonah@gmail.com"

    # Mot de passe d'application Gmail
    app.config["MAIL_PASSWORD"] = "gvaw upkq sbdw taaq"

    app.config["MAIL_DEFAULT_SENDER"] = (
        "INS Guinée",
        "boubacardiallokonah@gmail.com"
    )

    # ==========================
    # Initialisation
    # ==========================

    db.init_app(app)
    mail.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = "auth.connexion"
    login_manager.login_message = "Veuillez vous connecter."
    login_manager.login_message_category = "warning"

    from app.models import Utilisateur

    @login_manager.user_loader
    def load_user(user_id):
        return Utilisateur.query.get(int(user_id))

    # ==========================
    # Enregistrement du Blueprint
    # ==========================

    from app.auth.routes import auth

    app.register_blueprint(auth)

    # ==========================
    # Affichage des routes (DEBUG)
    # ==========================

    print("\n===== ROUTES ENREGISTRÉES =====")
    for rule in app.url_map.iter_rules():
        print(rule)
    print("===============================\n")

    # ==========================
    # Route d'accueil
    # ==========================

    @app.route("/")
    def accueil():
        return redirect("/connexion")

    return app