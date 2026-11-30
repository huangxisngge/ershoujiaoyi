# -*- coding: utf-8 -*-
from app import app
from extend import db
from pojo import *  # noqa: F401,F403 - register all models before create_all


if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        print("Database tables are ready.", flush=True)
