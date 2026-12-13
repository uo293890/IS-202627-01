from app import create_app
import os
import logging

logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s: %(message)s')

modo = os.getenv("DEPLOYMENT_MODE", "production")
app = create_app(modo)
