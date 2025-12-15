from flask import Flask, render_template
from config import SQLALCHEMY_DATABASE_URI, SQLALCHEMY_TRACK_MODIFICATIONS, SECRET_KEY
from models import db, NavItem, Record
from db_utils import init_db, ensure_passwords_hashed
from auth import auth_bp, login_manager
from admin import admin_bp
from records import records_bp
from analysis import timeseries
from flask_login import current_user
import plotly.express as px
import plotly
import json

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = SQLALCHEMY_DATABASE_URI
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = SQLALCHEMY_TRACK_MODIFICATIONS
app.config['SECRET_KEY'] = SECRET_KEY

# Initialize extensions
db.init_app(app)
login_manager.init_app(app)

# Register blueprints
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(records_bp)

@app.route('/')
def index():
    return render_template('index.html')

# -------------------- Charts Route --------------------
@app.route('/charts')
def charts():
    records = Record.query.order_by(Record.recorded_at).all()
    ts = timeseries(records, 'D')

    if ts.empty:
        # Provide dummy zero-data so Plotly doesn't break
        import pandas as pd
        import datetime
        ts = pd.DataFrame({
            'recorded_at': [datetime.datetime.now()],
            'amount': [0]
        })

    import plotly.express as px
    fig = px.line(ts, x='recorded_at', y='amount', title='Daily totals')
    fig_json = fig.to_json()
    return render_template('charts.html', fig_json=fig_json)




# -------------------- Context Processor --------------------
@app.context_processor
def inject_nav():
    nav_items = []
    try:
        items = NavItem.query.filter_by(visible=True).order_by(NavItem.position).all()
        for it in items:
            allowed = True
            role_name = current_user.role.name if current_user.is_authenticated and current_user.role else None
            if it.roles_allowed and role_name:
                allowed = role_name in [r.strip() for r in it.roles_allowed.split(',')]
            if it.roles_allowed and not role_name:
                allowed = False
            if allowed:
                nav_items.append({'title': it.title, 'endpoint': it.endpoint})
    except Exception:
        nav_items = []
    return dict(nav_items=nav_items)

# -------------------- Run --------------------
if __name__ == '__main__':
    with app.app_context():
        init_db(app)
        changed = ensure_passwords_hashed(app)
        if changed:
            print(f"Hashed {changed} seed passwords")
    app.run(debug=True, port=5000)
