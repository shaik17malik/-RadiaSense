from _common import ROOT
from backend import db, config
db.init_db(); print("Database ready:", config.DB_PATH)
