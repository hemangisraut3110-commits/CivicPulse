"""Local smoke check for CivicPulse. Run: python verify_release.py"""
import os, tempfile
from fastapi.testclient import TestClient

fd, db_path = tempfile.mkstemp(suffix='.db')
os.close(fd)
os.environ['DATABASE_PATH'] = db_path

from backend.main import app

with TestClient(app) as client:
    checks = [('/', 'GET'), ('/api/health', 'GET'), ('/api/overview', 'GET'),
              ('/api/sites', 'GET'), ('/api/complaints', 'GET'),
              ('/api/inspections', 'GET'), ('/api/resolutions', 'GET'),
              ('/api/evaluation', 'GET'), ('/docs', 'GET')]
    for path, method in checks:
        response = client.get(path)
        assert response.status_code == 200, (path, response.status_code, response.text)
        print(f'PASS {method} {path}')
    response = client.post('/api/plan', json={'budget': 4, 'min_wards': 2})
    assert response.status_code == 200
    print('PASS POST /api/plan')
    response = client.post('/api/complaints', json={
        'ward': 'Verification Ward', 'issue_type': 'Road damage',
        'description': 'Smoke-test report', 'latitude': 18.52, 'longitude': 73.85
    })
    assert response.status_code == 200
    print('PASS POST /api/complaints')
    response = client.post('/api/inspections', json={
        'site_id': 'SITE-001', 'outcome': 'CONFIRMED', 'notes': 'Smoke test'
    })
    assert response.status_code == 200
    print('PASS POST /api/inspections')
    response = client.post('/api/resolutions', json={
        'site_id': 'SITE-001', 'department': 'Roads', 'status': 'OPEN'
    })
    assert response.status_code == 200
    print('PASS POST /api/resolutions')

os.remove(db_path)
print('All release smoke checks passed.')
