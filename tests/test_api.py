import pytest
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
from main import app, items_store

@pytest.fixture
def client():
    app.config['TESTING'] = True
    items_store.clear()
    with app.test_client() as client:
        yield client

# ── Health checks ─────────────────────────────────────────────────────────────

def test_health_returns_200(client):
    response = client.get('/health')
    assert response.status_code == 200
    assert response.get_json()['status'] == 'healthy'

def test_ready_returns_200(client):
    response = client.get('/ready')
    assert response.status_code == 200

# ── GET /api/v1/items ─────────────────────────────────────────────────────────

def test_get_items_empty(client):
    response = client.get('/api/v1/items')
    assert response.status_code == 200
    assert response.get_json()['count'] == 0

def test_get_items_after_create(client):
    client.post('/api/v1/items', json={'name': 'Widget', 'description': 'A test widget'})
    response = client.get('/api/v1/items')
    assert response.get_json()['count'] == 1

# ── POST /api/v1/items ────────────────────────────────────────────────────────

def test_create_item_success(client):
    response = client.post('/api/v1/items', json={'name': 'Widget', 'description': 'A widget'})
    assert response.status_code == 201
    data = response.get_json()
    assert data['name'] == 'Widget'
    assert 'id' in data

def test_create_item_missing_name(client):
    response = client.post('/api/v1/items', json={'description': 'No name'})
    assert response.status_code == 400

def test_create_item_no_body(client):
    response = client.post('/api/v1/items', json={})
    assert response.status_code == 400

# ── GET /api/v1/items/<id> ────────────────────────────────────────────────────

def test_get_item_by_id(client):
    create = client.post('/api/v1/items', json={'name': 'Gadget'})
    item_id = create.get_json()['id']
    response = client.get(f'/api/v1/items/{item_id}')
    assert response.status_code == 200
    assert response.get_json()['name'] == 'Gadget'

def test_get_item_not_found(client):
    response = client.get('/api/v1/items/999')
    assert response.status_code == 404

# ── PUT /api/v1/items/<id> ────────────────────────────────────────────────────

def test_update_item(client):
    create = client.post('/api/v1/items', json={'name': 'Old Name'})
    item_id = create.get_json()['id']
    response = client.put(f'/api/v1/items/{item_id}', json={'name': 'New Name'})
    assert response.status_code == 200
    assert response.get_json()['name'] == 'New Name'

def test_update_item_not_found(client):
    response = client.put('/api/v1/items/999', json={'name': 'Ghost'})
    assert response.status_code == 404

# ── DELETE /api/v1/items/<id> ─────────────────────────────────────────────────

def test_delete_item(client):
    create = client.post('/api/v1/items', json={'name': 'ToDelete'})
    item_id = create.get_json()['id']
    response = client.delete(f'/api/v1/items/{item_id}')
    assert response.status_code == 200
    assert client.get(f'/api/v1/items/{item_id}').status_code == 404

def test_delete_item_not_found(client):
    response = client.delete('/api/v1/items/999')
    assert response.status_code == 404

# ── Metrics ───────────────────────────────────────────────────────────────────

def test_metrics_endpoint(client):
    response = client.get('/metrics')
    assert response.status_code == 200
    assert b'app_request_count_total' in response.data
