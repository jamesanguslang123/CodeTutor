import sys
sys.path.append(r'C:\\James code\\codetutor_websit\\backend')
from app import app
client = app.test_client()
# Run code that uses str(input())
res = client.post('/run', json={'code':'x = str(input())\nprint(\"Got\", x)'})
print('run status', res.status_code, res.get_json())
sid = res.get_json().get('session_id')
# poll until waiting
import time
while True:
    stat = client.post('/status', json={'session_id':sid})
    data = stat.get_json()
    if data.get('waiting'):
        print('waiting prompt', data.get('prompt'))
        break
    time.sleep(0.1)
# send integer input
inp = client.post('/input', json={'session_id':sid, 'value':'5'})
print('input response', inp.status_code, inp.get_json())
# final poll
while True:
    fin = client.post('/status', json={'session_id':sid})
    fdata = fin.get_json()
    if fdata.get('finished'):
        print('final', fdata)
        break
    time.sleep(0.1)
