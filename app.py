from flask import Flask, render_template, jsonify
from driver_scheduler import run_driver_schedule

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/run-schedule")
def run_schedule():
    schedule = run_driver_schedule()
    return jsonify(schedule)

if __name__ == "__main__":
    app.run(debug=True)