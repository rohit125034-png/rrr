from flask import Flask, jsonify

app = Flask(__name__)

@app.route("/")
def home():
    return jsonify({
        "status": "running",
        "service": "Telegram Quiz Importer"
    })

@app.route("/health")
def health():
    return jsonify({"healthy": True})
