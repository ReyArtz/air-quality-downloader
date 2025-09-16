from flask import Flask, render_template, request, jsonify, send_file, make_response
import requests
import pandas as pd
import json
from datetime import datetime, timedelta
import io
import os
from urllib.parse import quote

# 🔹 AQI visualization imports
from main.src.services.AqiVisualizationService import AqiVisualizationService, aqi_bp

app = Flask(__name__)



@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')


# ----------------------------
# 🔹 New AQI visualization routes
# ----------------------------
@app.route('/visualization')
def visualization_page():
    """AQI Grid Visualization page"""
    return render_template('visualization.html')

@app.route('/map')
def map_page():
    """Air Quality Map page"""
    return render_template('map.html')
    return render_template('visualization.html')