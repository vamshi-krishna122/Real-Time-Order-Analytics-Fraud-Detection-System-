from flask import Flask, jsonify
from json_reading import daily_revenue_query_fun,hourly_revenue_query_fun,city_wise_revenue_query_fun,top10_users_queries

app = Flask(__name__)


@app.route('/')
def index():
    return "Welcome to the Order Metrics API"

@app.route("/metrics/daily-revenue", methods=["GET"])
def daily_revenue():
    return jsonify(daily_revenue_query_fun())

@app.route("/metrics/hourly-revenue", methods=["GET"])
def hourly_revenue():
    return jsonify(hourly_revenue_query_fun())

@app.route("/metrics/city-wise-revenue", methods=["GET"])
def city_wise_revenue():
    return jsonify(city_wise_revenue_query_fun())

@app.route('/metrics/top-users',method=['GET'])
def top10_users():
    return jsonify(top10_users_queries())

if __name__ == "__main__":
    app.run(debug=True)
