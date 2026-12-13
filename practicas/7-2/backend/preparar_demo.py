"""Inicializa SOLO una BD vacia. Nunca borra ni sustituye datos anteriores."""
from app import create_app, db
from app.models import Amigo
from sqlalchemy import inspect
from flask_migrate import upgrade
from pathlib import Path

app = create_app('production')
with app.app_context():
    if inspect(db.engine).get_table_names():
        raise SystemExit('La BD ya tiene tablas; no se ha modificado')
    upgrade(directory=str(Path(__file__).with_name('migrations')))
    db.session.add_all([
        Amigo(name='Alumno', lati='43.3623', longi='-5.8494'),
        Amigo(name='Ana', lati='48.8583', longi='2.2944'),
        Amigo(name='Luis', lati='40.4168', longi='-3.7038'),
        Amigo(name='Marta', lati='51.5074', longi='-0.1278'),
    ])
    db.session.commit()
    print('Demo: 4 amigos ficticios, sin tokens; base nueva')
