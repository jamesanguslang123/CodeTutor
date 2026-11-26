import sys, os
sys.path.append('c:/James code/codetutor_websit/backend')
from app import app
client = app.test_client()
# POST /run
run_resp = client.post('/run', json={'code': 'print(1)'})
print('run status', run_resp.status_code)
print('run json', run_resp.get_json())
if run_resp.status_code == 200:
    sid = run_resp.get_json()['session_id']
    status_resp = client.post('/status', json={'session_id': sid})
    print('status status', status_resp.status_code)
    print('status json', status_resp.get_json())
