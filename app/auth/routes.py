from flask import (
    Blueprint,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    Response,
    send_file,
    current_app
)

from flask_login import (
    login_user,
    logout_user,
    login_required,
    current_user
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from flask_mail import Message

from openpyxl import Workbook
from io import BytesIO
import csv

from app import db, mail

from app.models import (
    Utilisateur,
    Conge,
    Direction,
    SousDirection
)

import secrets
from itsdangerous import URLSafeTimedSerializer
from datetime import timedelta
from sqlalchemy import func, extract

auth = Blueprint("auth", __name__)


# ==========================
# INSCRIPTION
# ==========================

@auth.route("/inscription", methods=["GET", "POST"])
def inscription():

    # Charger les directions et sous-directions
    directions = Direction.query.order_by(
        Direction.nom_direction
    ).all()

    sous_directions = SousDirection.query.order_by(
        SousDirection.nom_sous_direction
    ).all()

    if request.method == "POST":

        nom = request.form.get("nom")
        prenom = request.form.get("prenom")
        email = request.form.get("email")
        telephone = request.form.get("telephone")
        type_agent = request.form.get("type_agent")
        matricule = request.form.get("matricule")

        direction_id = int(request.form.get("direction_id"))
        sous_direction_id = int(request.form.get("sous_direction_id"))

        mot_de_passe = generate_password_hash(
            request.form.get("mot_de_passe")
        )

        # Vérification matricule
        if type_agent == "fonctionnaire" and not matricule:

            flash(
                "Le matricule est obligatoire pour un fonctionnaire.",
                "danger"
            )

            return render_template(
                "inscription.html",
                directions=directions,
                sous_directions=sous_directions
            )

        # Vérification email
        existant = Utilisateur.query.filter_by(email=email).first()

        if existant:

            flash(
                "Cet email existe déjà.",
                "danger"
            )

            return render_template(
                "inscription.html",
                directions=directions,
                sous_directions=sous_directions
            )

        utilisateur = Utilisateur(

            nom=nom,
            prenom=prenom,
            email=email,
            telephone=telephone,

            type_agent=type_agent,
            matricule=matricule,

            role="AGENT",

            direction_id=direction_id,
            sous_direction_id=sous_direction_id,

            mot_de_passe=mot_de_passe

        )

        db.session.add(utilisateur)
        db.session.commit()

        flash(
            "Compte créé avec succès. Connectez-vous.",
            "success"
        )

        return redirect(url_for("auth.connexion"))

    return render_template(
        "inscription.html",
        directions=directions,
        sous_directions=sous_directions
    )


# ==========================
# CONNEXION
# ==========================

@auth.route("/connexion", methods=["GET", "POST"])
def connexion():

    if request.method == "POST":

        email = request.form.get("email")
        mot_de_passe = request.form.get("mot_de_passe")

        utilisateur = Utilisateur.query.filter_by(
            email=email
        ).first()

        print("Email :", email)
        print("Utilisateur :", utilisateur)

        if utilisateur and check_password_hash(
            utilisateur.mot_de_passe,
            mot_de_passe
        ):

            print("Connexion réussie")
            print("Rôle :", utilisateur.role)

            login_user(utilisateur)
            if utilisateur.doit_changer_mdp:
                lash("Veuillez définir votre nouveau mot de passe.", "warning")
                return redirect(url_for("auth.changer_mot_de_passe"))

            flash(
                "Connexion réussie.",
                "success"
            )

            return redirect(url_for("auth.dashboard"))

        flash(
            "Email ou mot de passe incorrect.",
            "danger"
        )

        return render_template("connexion.html")

    # IMPORTANT : lorsque la page est ouverte en GET
    return render_template("connexion.html")


@auth.route("/dashboard")
@login_required
def dashboard():

    if current_user.role == "DRH":

        total = Conge.query.count()

        approuves = Conge.query.filter_by(
            statut="APPROUVE"
        ).count()

        refuses = Conge.query.filter_by(
            statut="REFUSE"
        ).count()

        attente = Conge.query.filter_by(
            statut="EN_ATTENTE"
        ).count()

        derniers = Conge.query.order_by(
            Conge.id.desc()
        ).limit(5).all()

        return render_template(
            "dashboard_agent.html",
            total=total,
            approuves=approuves,
            refuses=refuses,
            attente=attente,
            derniers=derniers
        )

    return render_template("dashboard_agent.html")

# ==========================
# NOUVELLE DEMANDE
# ==========================

from datetime import datetime

from datetime import datetime, date

@auth.route("/nouveau_conge", methods=["GET", "POST"])
@login_required
def nouveau_conge():

    if request.method == "POST":

        date_debut = datetime.strptime(
            request.form.get("date_debut"),
            "%Y-%m-%d"
        ).date()

        date_fin = datetime.strptime(
            request.form.get("date_fin"),
            "%Y-%m-%d"
        ).date()

        # Date de début >= aujourd'hui
        if date_debut < date.today():
            flash(
                "La date de début ne peut pas être antérieure à aujourd'hui.",
                "danger"
            )
            return redirect(url_for("auth.nouveau_conge"))

        # Date de fin >= date début
        if date_fin < date_debut:
            flash(
                "La date de fin doit être postérieure ou égale à la date de début.",
                "danger"
            )
            return redirect(url_for("auth.nouveau_conge"))

        conge = Conge(
            utilisateur_id=current_user.id,
            date_debut=date_debut,
            date_fin=date_fin,
            motif=request.form.get("motif"),
            statut="EN_ATTENTE"
        )

        db.session.add(conge)
        db.session.commit()

        flash(
            "Votre demande de congé a été enregistrée.",
            "success"
        )

        return redirect(url_for("auth.mes_conges"))

    return render_template(
        "nouveau_conge.html",
        aujourdhui=date.today().isoformat()
    )


# ==========================
# MES CONGES
# ==========================

@auth.route("/mes_conges")
@login_required
def mes_conges():

    if current_user.role == "DRH":
        # Le DRH voit TOUTES les demandes de TOUS les agents
        conges = Conge.query.order_by(Conge.id.desc()).all()
    else:
        # Un agent voit UNIQUEMENT ses propres demandes
        conges = Conge.query.filter_by(
            utilisateur_id=current_user.id
        ).order_by(Conge.id.desc()).all()

    return render_template("mes_conges.html", conges=conges)


# ==========================
# VALIDATION
# ==========================

@auth.route("/validation_conges")
@login_required
def validation_conges():

    if current_user.role != "DRH":
        flash("Accès refusé. Réservé au DRH.", "danger")
        return redirect(url_for("auth.dashboard"))

    conges = Conge.query.order_by(Conge.id.desc()).all()

    return render_template(
        "validation_conges.html",
        conges=conges
    )


# ==========================
# APPROUVER
# ==========================

@auth.route("/approuver_conge/<int:id_conge>")
@login_required
def approuver_conge(id_conge):

    conge = Conge.query.get_or_404(id_conge)

    conge.statut = "APPROUVE"

    db.session.commit()

    # Envoi du mail
    msg = Message(
        subject="Demande de congé approuvée",
        recipients=[conge.utilisateur.email]
    )

    msg.body = f"""
Bonjour {conge.utilisateur.prenom} {conge.utilisateur.nom},

Votre demande de congé a été APPROUVÉE par la Direction des Ressources Humaines.

Date début : {conge.date_debut}
Date fin   : {conge.date_fin}

Merci.

INS Guinée
Direction des Ressources Humaines
"""

    mail.send(msg)

    flash(
        "Congé approuvé et e-mail envoyé.",
        "success"
    )

    return redirect(url_for("auth.validation_conges"))


# ==========================
# REFUSER
# ==========================

@auth.route("/refuser_conge/<int:id_conge>")
@login_required
def refuser_conge(id_conge):

    conge = Conge.query.get_or_404(id_conge)

    conge.statut = "REFUSE"

    db.session.commit()

    # Envoi du mail
    msg = Message(
        subject="Demande de congé refusée",
        recipients=[conge.utilisateur.email]
    )

    msg.body = f"""Bonjour {conge.utilisateur.prenom} {conge.utilisateur.nom},

Nous avons le plaisir de vous informer que votre demande de congé a été APPROUVÉE par la Direction des Ressources Humaines.

Détails de votre congé :
- Date de début : {conge.date_debut.strftime('%d/%m/%Y')}
- Date de fin : {conge.date_fin.strftime('%d/%m/%Y')}
- Motif : {conge.motif}

Nous vous souhaitons un excellent congé.

Pour toute question relative à cette décision, n'hésitez pas à contacter la Direction des Ressources Humaines.

Cordialement,

Direction des Ressources Humaines
Institut National de la Statistique
République de Guinée
"""
    mail.send(msg)

    flash(
        "Congé refusé et e-mail envoyé.",
        "warning"
    )

    return redirect(url_for("auth.validation_conges"))

print("JE PASSE AVANT STATISTIQUES")

# ==========================
# STATISTIQUES
# ==========================

# ==========================
# SOUS-DIRECTIONS PAR DIRECTION
# ==========================

from flask import jsonify

@auth.route("/sous_directions/<int:direction_id>")
def sous_directions(direction_id):

    sous_directions = SousDirection.query.filter_by(
        direction_id=direction_id
    ).order_by(
        SousDirection.nom_sous_direction
    ).all()

    return jsonify([
        {
            "id": sd.id,
            "nom": sd.nom_sous_direction
        }
        for sd in sous_directions
    ])

# ==========================
# GESTION DES UTILISATEURS
# ==========================

@auth.route("/gestion_utilisateurs")
@login_required
def gestion_utilisateurs():

    if current_user.role not in ["DRH", "ADMIN"]:
        flash("Accès refusé.", "danger")
        return redirect(url_for("auth.dashboard"))

    utilisateurs = Utilisateur.query.order_by(
        Utilisateur.nom
    ).all()

    return render_template(
        "gestion_utilisateurs.html",
        utilisateurs=utilisateurs
    )
    

@auth.route("/ajouter_utilisateur", methods=["GET", "POST"])
@login_required
def ajouter_utilisateur():

    if current_user.role not in ["DRH", "ADMIN"]:
        flash("Accès refusé.", "danger")
        return redirect(url_for("auth.dashboard"))

    directions = Direction.query.order_by(
        Direction.nom_direction
    ).all()

    sous_directions = SousDirection.query.order_by(
        SousDirection.nom_sous_direction
    ).all()

    superieurs = Utilisateur.query.filter(
        Utilisateur.role.in_(["CHEF", "DIRECTEUR", "DRH"])
    ).all()

    if request.method == "POST":

        nom = request.form["nom"]
        prenom = request.form["prenom"]
        email = request.form["email"]
        telephone = request.form["telephone"]
        type_agent = request.form["type_agent"]
        matricule = request.form["matricule"]
        role = request.form["role"]

        direction_id = int(request.form["direction_id"])
        sous_direction_id = int(request.form["sous_direction_id"])

        superieur = request.form["superieur_id"]
        superieur_id = int(superieur) if superieur else None

        mot_de_passe_genere = "INS-" + secrets.token_hex(3).upper()

        # Vérification de l'email
        if Utilisateur.query.filter_by(email=email).first():
            flash("Cet email existe déjà.", "danger")
            return redirect(url_for("auth.ajouter_utilisateur"))

        # Vérification du matricule
        if matricule:
            if Utilisateur.query.filter_by(matricule=matricule).first():
                flash("Ce matricule existe déjà.", "danger")
                return redirect(url_for("auth.ajouter_utilisateur"))

        utilisateur = Utilisateur(
            nom=nom,
            prenom=prenom,
            email=email,
            telephone=telephone,
            type_agent=type_agent,
            matricule=matricule,
            role=role,
            direction_id=direction_id,
            sous_direction_id=sous_direction_id,
            superieur_id=superieur_id,
            mot_de_passe=generate_password_hash(mot_de_passe_genere),
            doit_changer_mdp=True
        )

        db.session.add(utilisateur)
        db.session.commit()

        flash(
        f"Utilisateur ajouté avec succès. Mot de passe temporaire : {mot_de_passe_genere} "
        f"(à communiquer à l'agent, il devra le changer à sa première connexion).",
        "success"
)

        return redirect(url_for("auth.gestion_utilisateurs"))
    
    


    # ===============================
    # IMPORTANT : affichage du formulaire
    # ===============================
    return render_template(
        "ajouter_utilisateur.html",
        directions=directions,
        sous_directions=sous_directions,
        superieurs=superieurs
    )

@auth.route("/modifier_utilisateur/<int:id>", methods=["GET", "POST"])
@login_required
def modifier_utilisateur(id):

    if current_user.role not in ["ADMIN", "DRH"]:
        flash("Accès refusé.", "danger")
        return redirect(url_for("auth.dashboard"))

    utilisateur = Utilisateur.query.get_or_404(id)

    directions = Direction.query.order_by(
        Direction.nom_direction
    ).all()

    sous_directions = SousDirection.query.order_by(
        SousDirection.nom_sous_direction
    ).all()

    superieurs = Utilisateur.query.filter(
        Utilisateur.id != id
    ).all()

    if request.method == "POST":

        utilisateur.nom = request.form["nom"]
        utilisateur.prenom = request.form["prenom"]
        utilisateur.email = request.form["email"]
        utilisateur.telephone = request.form["telephone"]
        utilisateur.type_agent = request.form["type_agent"]
        utilisateur.matricule = request.form["matricule"]
        utilisateur.role = request.form["role"]

        utilisateur.direction_id = int(request.form["direction_id"])
        utilisateur.sous_direction_id = int(request.form["sous_direction_id"])

        superieur = request.form["superieur_id"]
        utilisateur.superieur_id = int(superieur) if superieur else None

        db.session.commit()

        flash("Utilisateur modifié avec succès.", "success")

        return redirect(url_for("auth.gestion_utilisateurs"))

    return render_template(
        "modifier_utilisateur.html",
        utilisateur=utilisateur,
        directions=directions,
        sous_directions=sous_directions,
        superieurs=superieurs
    )

from sqlalchemy.exc import IntegrityError


@auth.route("/supprimer_utilisateur/<int:id>")
@login_required
def supprimer_utilisateur(id):

    if current_user.role not in ["ADMIN", "DRH"]:
        flash("Accès refusé.", "danger")
        return redirect(url_for("auth.dashboard"))

    utilisateur = Utilisateur.query.get_or_404(id)

    # Empêcher un DRH de se supprimer lui-même
    if utilisateur.id == current_user.id:
        flash("Vous ne pouvez pas supprimer votre propre compte.", "danger")
        return redirect(url_for("auth.gestion_utilisateurs"))

    # Détacher les agents qui ont cet utilisateur comme supérieur
    subordonnes = Utilisateur.query.filter_by(superieur_id=utilisateur.id).all()
    for sub in subordonnes:
        sub.superieur_id = None

    # Supprimer d'abord les congés liés à cet utilisateur
    Conge.query.filter_by(utilisateur_id=utilisateur.id).delete()

    try:
        db.session.delete(utilisateur)
        db.session.commit()

        flash("Utilisateur supprimé.", "success")

    except IntegrityError:
        db.session.rollback()
        flash(
            "Impossible de supprimer cet utilisateur : il est encore lié à des données existantes.",
            "danger"
        )

    return redirect(url_for("auth.gestion_utilisateurs"))



@auth.route("/statistiques")
@login_required
def statistiques():

    if current_user.role != "DRH":
        flash("Accès réservé au DRH.", "danger")
        return redirect(url_for("auth.dashboard"))

    # ==========================
    # FILTRES (année, direction, statut)
    # ==========================
    annee_filtre = request.args.get("annee", type=int)
    direction_filtre = request.args.get("direction_id", type=int)
    statut_filtre = request.args.get("statut")

    query = Conge.query

    if annee_filtre:
        query = query.filter(extract("year", Conge.date_debut) == annee_filtre)

    if direction_filtre:
        query = query.join(
            Utilisateur, Conge.utilisateur_id == Utilisateur.id
        ).filter(Utilisateur.direction_id == direction_filtre)

    if statut_filtre:
        query = query.filter(Conge.statut == statut_filtre)

    conges_filtres = query.all()

    total = len(conges_filtres)
    approuves = len([c for c in conges_filtres if c.statut == "APPROUVE"])
    refuses = len([c for c in conges_filtres if c.statut == "REFUSE"])
    attente = len([c for c in conges_filtres if c.statut == "EN_ATTENTE"])

    taux_approbation = round(approuves * 100 / total, 1) if total else 0
    taux_refus = round(refuses * 100 / total, 1) if total else 0
    taux_attente = round(attente * 100 / total, 1) if total else 0

    # ==========================
    # Années disponibles (pour le filtre)
    # ==========================
    annees_dispo = (
        db.session.query(extract("year", Conge.date_debut))
        .distinct()
        .order_by(extract("year", Conge.date_debut).desc())
        .all()
    )
    annees_dispo = [int(a[0]) for a in annees_dispo if a[0] is not None]

    # ==========================
    # Liste des directions (pour le filtre)
    # ==========================
    directions_liste = Direction.query.order_by(Direction.nom_direction).all()

    # ==========================
    # Congés approuvés par direction (respecte le filtre année)
    # ==========================
    directions_stats_query = (
        db.session.query(
            Direction.id,
            Direction.nom_direction,
            func.count(Conge.id)
        )
        .join(Utilisateur, Utilisateur.direction_id == Direction.id)
        .join(Conge, Conge.utilisateur_id == Utilisateur.id)
        .filter(Conge.statut == "APPROUVE")
    )

    if annee_filtre:
        directions_stats_query = directions_stats_query.filter(
            extract("year", Conge.date_debut) == annee_filtre
        )

    directions_stats = directions_stats_query.group_by(
        Direction.id, Direction.nom_direction
    ).all()

    labels_direction = [d[1] for d in directions_stats]
    valeurs_direction = [d[2] for d in directions_stats]

    # ==========================
    # % congés approuvés par direction
    # ==========================
    total_approuves_global = sum(valeurs_direction) if valeurs_direction else 0
    pourcentage_direction = [
        round(v * 100 / total_approuves_global, 1) if total_approuves_global else 0
        for v in valeurs_direction
    ]

    # ==========================
    # Top 5 directions
    # ==========================
    top5 = sorted(
        zip(labels_direction, valeurs_direction),
        key=lambda x: x[1],
        reverse=True
    )[:5]

    # ==========================
    # Nombre d'agents par direction
    # ==========================
    agents_par_direction = (
        db.session.query(
            Direction.nom_direction,
            func.count(Utilisateur.id)
        )
        .join(Utilisateur, Utilisateur.direction_id == Direction.id)
        .group_by(Direction.nom_direction)
        .all()
    )
    labels_agents = [a[0] for a in agents_par_direction]
    valeurs_agents = [a[1] for a in agents_par_direction]

    # ==========================
    # Évolution mensuelle (respecte le filtre année)
    # ==========================
    par_mois_query = db.session.query(
        extract("month", Conge.date_debut),
        func.count(Conge.id)
    )

    if annee_filtre:
        par_mois_query = par_mois_query.filter(
            extract("year", Conge.date_debut) == annee_filtre
        )

    par_mois = par_mois_query.group_by(
        extract("month", Conge.date_debut)
    ).order_by(
        extract("month", Conge.date_debut)
    ).all()

    mois_noms = [
        "Jan", "Fév", "Mar", "Avr", "Mai", "Juin",
        "Juil", "Août", "Sep", "Oct", "Nov", "Déc"
    ]

    labels_mois = [mois_noms[int(x[0]) - 1] for x in par_mois if x[0] is not None]
    valeurs_mois = [x[1] for x in par_mois if x[0] is not None]

    # ==========================
    # Alertes : directions avec trop de congés simultanés
    # ==========================
    SEUIL_ALERTE = 3

    alertes = []

    for direction in directions_liste:

        conges_direction = (
            Conge.query
            .join(Utilisateur, Conge.utilisateur_id == Utilisateur.id)
            .filter(Utilisateur.direction_id == direction.id)
            .filter(Conge.statut.in_(["APPROUVE", "EN_ATTENTE"]))
            .all()
        )

        max_simultane = 0

        for c in conges_direction:
            simultane = sum(
                1 for c2 in conges_direction
                if c.date_debut <= c2.date_fin and c2.date_debut <= c.date_fin
            )
            max_simultane = max(max_simultane, simultane)

        if max_simultane >= SEUIL_ALERTE:
            alertes.append({
                "direction": direction.nom_direction,
                "nombre": max_simultane
            })

    # ==========================
    # Congés en cours aujourd'hui (calendrier)
    # ==========================
    aujourdhui = date.today()

    conges_en_cours = (
        Conge.query
        .filter(Conge.date_debut <= aujourdhui)
        .filter(Conge.date_fin >= aujourdhui)
        .filter(Conge.statut == "APPROUVE")
        .all()
    )

    return render_template(
        "statistiques.html",
        total=total,
        approuves=approuves,
        refuses=refuses,
        attente=attente,
        taux_approbation=taux_approbation,
        taux_refus=taux_refus,
        taux_attente=taux_attente,
        labels_direction=labels_direction,
        valeurs_direction=valeurs_direction,
        pourcentage_direction=pourcentage_direction,
        top5=top5,
        labels_agents=labels_agents,
        valeurs_agents=valeurs_agents,
        labels_mois=labels_mois,
        valeurs_mois=valeurs_mois,
        annees_dispo=annees_dispo,
        directions_liste=directions_liste,
        annee_filtre=annee_filtre,
        direction_filtre=direction_filtre,
        statut_filtre=statut_filtre,
        alertes=alertes,
        conges_en_cours=conges_en_cours
    )



# ==========================
# DECONNEXION
# ==========================

@auth.route("/logout")
@login_required
def logout():

    logout_user()

    flash(
        "Vous êtes déconnecté.",
        "info"
    )

    return redirect(url_for("auth.connexion"))



@auth.route("/export_csv")
@login_required
def export_csv():

    conges = Conge.query.order_by(Conge.id.desc()).all()

    lignes = []
    lignes.append("ID,Nom,Prénom,Type agent,Direction,Sous-direction,Début,Fin,Motif,Statut")

    for c in conges:
        lignes.append(
            f"{c.id},"
            f"{c.utilisateur.nom},"
            f"{c.utilisateur.prenom},"
            f"{c.utilisateur.type_agent},"
            f"{c.utilisateur.direction.nom_direction if c.utilisateur.direction else ''},"
            f"{c.utilisateur.sous_direction.nom_sous_direction if c.utilisateur.sous_direction else ''},"
            f"{c.date_debut},"
            f"{c.date_fin},"
            f"\"{c.motif}\","
            f"{c.statut}"
        )

    contenu = "\n".join(lignes)

    return Response(
        contenu,
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=conges.csv"
        }
    )

    
@auth.route("/export_excel")
@login_required
def export_excel():

    conges = Conge.query.order_by(Conge.id.desc()).all()

    wb = Workbook()

    ws = wb.active

    ws.title = "Congés"

    ws.append([
        "ID",
        "Nom",
        "Prénom",
        "Type agent",
        "Direction",
        "Sous-direction",
        "Début",
        "Fin",
        "Motif",
        "Statut"
    ])

    for c in conges:

        ws.append([
            c.id,
            c.utilisateur.nom,
            c.utilisateur.prenom,
            c.utilisateur.type_agent,
            c.utilisateur.direction.nom_direction if c.utilisateur.direction else "",
            c.utilisateur.sous_direction.nom_sous_direction if c.utilisateur.sous_direction else "",
            str(c.date_debut),
            str(c.date_fin),
            c.motif,
            c.statut
        ])

    fichier = BytesIO()

    wb.save(fichier)

    fichier.seek(0)

    return send_file(
        fichier,
        download_name="conges.xlsx",
        as_attachment=True,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )


from openpyxl import load_workbook


@auth.route("/importer_conges", methods=["POST"])
@login_required
def importer_conges():

    if current_user.role != "DRH":
        flash("Accès refusé.", "danger")
        return redirect(url_for("auth.dashboard"))

    fichier = request.files.get("fichier")

    if not fichier or fichier.filename == "":
        flash("Aucun fichier sélectionné.", "danger")
        return redirect(url_for("auth.validation_conges"))

    wb = load_workbook(fichier)
    ws = wb.active

    lignes_ok = 0
    lignes_erreur = 0

    # On saute la ligne d'en-tête (ligne 1)
    for row in ws.iter_rows(min_row=2, values_only=True):

        if not row or not row[0]:
            continue

        email, date_debut_brut, date_fin_brut, motif, statut = (
            row[0], row[1], row[2], row[3], row[4]
        )

        utilisateur = Utilisateur.query.filter_by(email=email).first()

        if not utilisateur:
            lignes_erreur += 1
            continue

        try:
            date_debut = (
                date_debut_brut.date()
                if hasattr(date_debut_brut, "date")
                else datetime.strptime(str(date_debut_brut), "%Y-%m-%d").date()
            )
            date_fin = (
                date_fin_brut.date()
                if hasattr(date_fin_brut, "date")
                else datetime.strptime(str(date_fin_brut), "%Y-%m-%d").date()
            )
        except Exception:
            lignes_erreur += 1
            continue

        statut_valide = statut if statut in ["APPROUVE", "REFUSE", "EN_ATTENTE"] else "EN_ATTENTE"

        conge = Conge(
            utilisateur_id=utilisateur.id,
            date_debut=date_debut,
            date_fin=date_fin,
            motif=motif or "",
            statut=statut_valide
        )

        db.session.add(conge)
        lignes_ok += 1

    db.session.commit()

    flash(
        f"{lignes_ok} congé(s) importé(s) avec succès. {lignes_erreur} ligne(s) ignorée(s) (email introuvable ou date invalide).",
        "success" if lignes_ok else "warning"
    )

    return redirect(url_for("auth.validation_conges"))


# ==========================
# CHANGER MOT DE PASSE (connecté)
# ==========================

@auth.route("/changer_mot_de_passe", methods=["GET", "POST"])
@login_required
def changer_mot_de_passe():

    if request.method == "POST":

        ancien = request.form.get("ancien_mot_de_passe")
        nouveau = request.form.get("nouveau_mot_de_passe")
        confirmation = request.form.get("confirmation_mot_de_passe")

        # Si l'utilisateur n'est pas forcé (première connexion), on vérifie l'ancien mdp
        if not current_user.doit_changer_mdp:
            if not check_password_hash(current_user.mot_de_passe, ancien):
                flash("Ancien mot de passe incorrect.", "danger")
                return redirect(url_for("auth.changer_mot_de_passe"))

        if nouveau != confirmation:
            flash("Les deux mots de passe ne correspondent pas.", "danger")
            return redirect(url_for("auth.changer_mot_de_passe"))

        if len(nouveau) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères.", "danger")
            return redirect(url_for("auth.changer_mot_de_passe"))

        current_user.mot_de_passe = generate_password_hash(nouveau)
        current_user.doit_changer_mdp = False

        db.session.commit()

        flash("Mot de passe mis à jour avec succès.", "success")

        return redirect(url_for("auth.dashboard"))

    return render_template(
        "changer_mot_de_passe.html",
        premiere_connexion=current_user.doit_changer_mdp
    )


# ==========================
# MOT DE PASSE OUBLIÉ
# ==========================

def generer_serializer():
    return URLSafeTimedSerializer(current_app.config["SECRET_KEY"])


@auth.route("/mot_de_passe_oublie", methods=["GET", "POST"])
def mot_de_passe_oublie():

    if request.method == "POST":

        email = request.form.get("email")

        utilisateur = Utilisateur.query.filter_by(email=email).first()

        if utilisateur:

            s = generer_serializer()
            token = s.dumps(email, salt="reset-password")

            utilisateur.token_reset = token
            utilisateur.token_expiration = datetime.utcnow() + timedelta(hours=1)

            db.session.commit()

            lien = url_for("auth.reinitialiser_mot_de_passe", token=token, _external=True)

            msg = Message(
                subject="Réinitialisation de votre mot de passe - INS Guinée",
                recipients=[email]
            )

            msg.body = f"""
Bonjour {utilisateur.prenom} {utilisateur.nom},

Vous avez demandé la réinitialisation de votre mot de passe.

Cliquez sur le lien suivant pour définir un nouveau mot de passe (valable 1 heure) :
{lien}

Si vous n'êtes pas à l'origine de cette demande, ignorez cet e-mail.

INS Guinée
Direction des Ressources Humaines
"""

            mail.send(msg)

        # Message identique que l'email existe ou non (sécurité : pas de fuite d'information)
        flash(
            "Si cet email existe dans notre système, un lien de réinitialisation a été envoyé.",
            "info"
        )

        return redirect(url_for("auth.connexion"))

    return render_template("mot_de_passe_oublie.html")


@auth.route("/reinitialiser_mot_de_passe/<token>", methods=["GET", "POST"])
def reinitialiser_mot_de_passe(token):

    s = generer_serializer()

    try:
        email = s.loads(token, salt="reset-password", max_age=3600)
    except Exception:
        flash("Le lien de réinitialisation est invalide ou a expiré.", "danger")
        return redirect(url_for("auth.mot_de_passe_oublie"))

    utilisateur = Utilisateur.query.filter_by(email=email).first()

    if not utilisateur or utilisateur.token_reset != token:
        flash("Le lien de réinitialisation est invalide ou a expiré.", "danger")
        return redirect(url_for("auth.mot_de_passe_oublie"))

    if request.method == "POST":

        nouveau = request.form.get("nouveau_mot_de_passe")
        confirmation = request.form.get("confirmation_mot_de_passe")

        if nouveau != confirmation:
            flash("Les deux mots de passe ne correspondent pas.", "danger")
            return redirect(url_for("auth.reinitialiser_mot_de_passe", token=token))

        if len(nouveau) < 6:
            flash("Le mot de passe doit contenir au moins 6 caractères.", "danger")
            return redirect(url_for("auth.reinitialiser_mot_de_passe", token=token))

        utilisateur.mot_de_passe = generate_password_hash(nouveau)
        utilisateur.doit_changer_mdp = False
        utilisateur.token_reset = None
        utilisateur.token_expiration = None

        db.session.commit()

        flash("Mot de passe réinitialisé avec succès. Vous pouvez vous connecter.", "success")

        return redirect(url_for("auth.connexion"))

    return render_template("reinitialiser_mot_de_passe.html")


from openpyxl import load_workbook

@auth.route("/import_utilisateurs", methods=["GET", "POST"])
@login_required
def import_utilisateurs():
    if current_user.role not in ["DRH", "ADMIN"]:
        flash("Accès refusé.", "danger")
        return redirect(url_for("auth.dashboard"))

    if request.method == "POST":
        fichier = request.files.get("fichier")
        if not fichier:
            flash("Aucun fichier sélectionné.", "danger")
            return redirect(url_for("auth.import_utilisateurs"))

        wb = load_workbook(fichier)
        ws = wb["IMPORT_UTILISATEURS"]

        nb_ok, nb_erreur = 0, 0

        for row in ws.iter_rows(min_row=5, values_only=True):
            nom, prenom, email, tel, type_ag, matricule, role, dir_nom, sous_dir_nom, mdp = row
            if not nom:   # Ligne vide
                continue

            if Utilisateur.query.filter_by(email=email).first():
                nb_erreur += 1
                continue

            direction   = Direction.query.filter_by(nom_direction=dir_nom).first()
            sous_direct = SousDirection.query.filter_by(nom_sous_direction=sous_dir_nom).first()

            u = Utilisateur(
                nom=nom, prenom=prenom, email=email,
                telephone=tel, type_agent=type_ag,
                matricule=matricule or None,
                role=role or "AGENT",
                direction_id=direction.id if direction else None,
                sous_direction_id=sous_direct.id if sous_direct else None,
                mot_de_passe=generate_password_hash(str(mdp))
            )
            db.session.add(u)
            nb_ok += 1

        db.session.commit()
        flash(f"✅ {nb_ok} utilisateur(s) importé(s). ❌ {nb_erreur} doublon(s) ignoré(s).", "success")
        return redirect(url_for("auth.gestion_utilisateurs"))

    return render_template("import_utilisateurs.html")