from flask import render_template, redirect, url_for, request, abort
from . import html
from .. import db
from ..models import Amigo
from ..validacion import validar, guardar
from .. import fcm, models

@html.route("/amigos")
def tabla_amigos():
    amigos = Amigo.query.all()
    return render_template("tabla_amigos.html", amigos=amigos)

@html.route("/delete_amigo/<int:id>")
def delete_amigo(id):
    amigo = Amigo.query.get_or_404(id)
    db.session.delete(amigo)
    db.session.commit()
    fcm.notificar_amigos(models.get_all_devices(), "Amigo borrado via web")
    return redirect(url_for('html.tabla_amigos'))

@html.route("/new_amigo/")
def new_amigo():
    return render_template("edit_amigo.html", amigo=None)

@html.route("/edit_amigo/<int:id>")
def edit_amigo(id):
    amigo = Amigo.query.get_or_404(id)
    return render_template("edit_amigo.html", amigo=amigo)

@html.route("/save_amigo", methods=["POST"])
def save_amigo():
    id = request.form.get("id")
    # El campo se deja vacio para conservar el token sin mostrarlo en pantalla.
    device = request.form.get("device", "").strip()

    if id is None or id == "":
        validar(request.form, nuevo=True)
        name = request.form.get("name")
        if not name:
            abort(422)
        lati = request.form.get("lati", "0")
        longi = request.form.get("longi", "0")
        amigo = Amigo(name=name, lati=lati, longi=longi, device=device)
        db.session.add(amigo)
        guardar()
    else:
        try:
            numero = int(id)
        except ValueError:
            abort(422, "El id debe ser un entero")
        amigo = Amigo.query.get_or_404(numero)
        validar(request.form, amigo=amigo)
        name = request.form.get("name")
        if name: amigo.name = name
        lati = request.form.get("lati")
        if lati: amigo.lati = lati
        longi = request.form.get("longi")
        if longi: amigo.longi = longi
        if device:
            amigo.device = device
        if request.form.get('borrar_device') == 'si':
            amigo.device = None
        guardar()
    
    fcm.notificar_amigos(models.get_all_devices(), "Amigos modificados via web")
    return redirect(url_for("html.tabla_amigos"))
