from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
import time
import os
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter(
    'app_request_count_total',
    'Total request count',
    ['method', 'endpoint', 'status']
)
REQUEST_LATENCY = Histogram(
    'app_request_latency_seconds',
    'Request latency in seconds',
    ['endpoint']
)

# In-memory store (swap for RDS/DynamoDB in production)
items_store = {}

def track_metrics(endpoint, method, status):
    REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()

@app.before_request
def start_timer():
    request._start_time = time.time()

@app.after_request
def record_latency(response):
    latency = time.time() - request._start_time
    REQUEST_LATENCY.labels(endpoint=request.path).observe(latency)
    return response

# ── Health & readiness ────────────────────────────────────────────────────────

@app.route('/health', methods=['GET'])
def health():
    """Liveness probe — Kubernetes uses this to restart unhealthy pods."""
    return jsonify({"status": "healthy", "service": "devops-platform-api"}), 200

@app.route('/ready', methods=['GET'])
def ready():
    """Readiness probe — Kubernetes uses this before routing traffic."""
    return jsonify({"status": "ready"}), 200

# ── Metrics endpoint ──────────────────────────────────────────────────────────

@app.route('/metrics', methods=['GET'])
def metrics():
    """Prometheus scrape endpoint."""
    return generate_latest(), 200, {'Content-Type': CONTENT_TYPE_LATEST}

# ── Items API ─────────────────────────────────────────────────────────────────

@app.route('/api/v1/items', methods=['GET'])
def get_items():
    track_metrics('/api/v1/items', 'GET', 200)
    return jsonify({"items": list(items_store.values()), "count": len(items_store)}), 200

@app.route('/api/v1/items/<item_id>', methods=['GET'])
def get_item(item_id):
    item = items_store.get(item_id)
    if not item:
        track_metrics('/api/v1/items/{id}', 'GET', 404)
        return jsonify({"error": f"Item {item_id} not found"}), 404
    track_metrics('/api/v1/items/{id}', 'GET', 200)
    return jsonify(item), 200

@app.route('/api/v1/items', methods=['POST'])
def create_item():
    data = request.get_json()
    if not data or 'name' not in data:
        track_metrics('/api/v1/items', 'POST', 400)
        return jsonify({"error": "Field 'name' is required"}), 400
    item_id = str(len(items_store) + 1)
    item = {"id": item_id, "name": data['name'], "description": data.get('description', '')}
    items_store[item_id] = item
    logger.info(f"Created item {item_id}: {item['name']}")
    track_metrics('/api/v1/items', 'POST', 201)
    return jsonify(item), 201

@app.route('/api/v1/items/<item_id>', methods=['PUT'])
def update_item(item_id):
    if item_id not in items_store:
        track_metrics('/api/v1/items/{id}', 'PUT', 404)
        return jsonify({"error": f"Item {item_id} not found"}), 404
    data = request.get_json()
    items_store[item_id].update({k: v for k, v in data.items() if k != 'id'})
    track_metrics('/api/v1/items/{id}', 'PUT', 200)
    return jsonify(items_store[item_id]), 200

@app.route('/api/v1/items/<item_id>', methods=['DELETE'])
def delete_item(item_id):
    if item_id not in items_store:
        track_metrics('/api/v1/items/{id}', 'DELETE', 404)
        return jsonify({"error": f"Item {item_id} not found"}), 404
    deleted = items_store.pop(item_id)
    logger.info(f"Deleted item {item_id}")
    track_metrics('/api/v1/items/{id}', 'DELETE', 200)
    return jsonify({"message": f"Item {deleted['name']} deleted"}), 200

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV') == 'development'
    app.run(host='0.0.0.0', port=port, debug=debug)
