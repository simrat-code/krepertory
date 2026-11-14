#
# flask --app krep run --debug
#
# sudo apt-get update
# sudo apt-get install gcc build-essential
# pip install pyuwsgi
# uwsgi --ini wsgi.ini
#
# python wsgi.py
# http://127.0.0.1:5000/krep/home
#
# [wsgi:krep.sock] <--> [nginx] <--> [client]
#

import os
from flask import Flask

from . import krepapp
from . import krepconfig
from . import rag_utils


def create_app():
    app = Flask(__name__)

    environment = os.environ.get("FLASK_ENV", default="development")
    cfg = krepconfig.ProductionConfig() if environment == "production" else krepconfig.DevelopmentConfig()
    app.config.from_object(cfg)

    app.register_blueprint(krepapp.bp)

    return app
    