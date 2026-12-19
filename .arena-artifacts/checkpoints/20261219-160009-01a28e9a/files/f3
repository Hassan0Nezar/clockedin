from flask import Flask
from auth_routes import auth_bp
from dashboard_routes import dash_bp

app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = "clockedin_secret"

app.register_blueprint(auth_bp)
app.register_blueprint(dash_bp)

if __name__ == "__main__":
    app.run(debug=True)
