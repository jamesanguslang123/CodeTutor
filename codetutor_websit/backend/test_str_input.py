import threading, time, sys, os
sys.path.append(r'C:\\James code\\codetutor_websit\\backend')
from app import app
import requests

def run_app():
    app.run(port=5050, debug=False, use_reloader=False)

thread = threading.Thread(target=run_app, daemon=True)
thread.start()
time.sleep(1)
# send code with str(input)
payload = {'code': 'x = str(input())\nprint(\"Got\", x)'}
run_res = requests.post('http://127.0.0.1:5050/run', json=payload)
print('run', run_res.status_code, run_res.json())
sid = run_res.json().get('session_id')
# poll until waiting
while True:
    stat = requests.post('http://127.0.0.1:5050/status', json={'session_id': sid}).json()
    if stat.get('waiting'):
        print('waiting prompt:', stat.get('prompt'))
        break
    time.sleep(0.1)
# send integer input
inp_res = requests.post('http://127.0.0.1:5050/input', json={'session_id': sid, 'value': '5'})
print('input response', inp_res.status_code, inp_res.text)
# final poll
while True:
    fin = requests.post('http://127.0.0.1:5050/status', json={'session_id': sid}).json()
    if fin.get('finished'):
        print('final', fin)
        break
    time.sleep(0.1)
