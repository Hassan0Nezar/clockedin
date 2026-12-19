from waitress import serve
from app import app

# 0.0.0.0 means "accept connections from other machines on the network"
print("Clockedin is running. Open http://<this laptop's ip>:5000 from another device.")
serve(app, host="0.0.0.0", port=5000)
