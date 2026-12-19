import os
import secrets
from flask import Flask
from auth_routes import auth_bp
from dashboard_routes import dash_bp
from extras import extras_bp

app = Flask(__name__, template_folder="../templates", static_folder="../static")

# the secret key is kept in a file next to this script, made on the first run
key_file = os.path.join(os.path.dirname(__file__), "secret.key")
if not os.path.exists(key_file):
    with open(key_file, "w") as f:
        f.write(secrets.token_hex(32))
with open(key_file) as f:
    app.secret_key = f.read().strip()

app.register_blueprint(auth_bp)
app.register_blueprint(dash_bp)
app.register_blueprint(extras_bp)

# this is the development server, for the real one use serve.py
if __name__ == "__main__":
    app.run(debug=True)
