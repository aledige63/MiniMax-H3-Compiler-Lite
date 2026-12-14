"""Restart admission, LAN trust and lifecycle, using temporary archives only."""
from contextlib import closing
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, PropertyMock
from uuid import uuid4

from fastapi.testclient import TestClient
from app.api import create_app
from app.updates import Updates


class ServerControlTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = create_app(self.temp.name, lan=True, allowed_hosts=['mac.local','203.0.113.96','203.0.113.105'])
        self.shutdowns = []
        self.app.state.server_control.shutdown = lambda: self.shutdowns.append(True)
        self.client = TestClient(self.app, base_url='http://mac.local:8767', client=('203.0.113.40', 5000))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp.cleanup()

    def command(self):
        return dict(command_id=str(uuid4()), instance_id=self.app.state.server_control.instance_id, confirmed=True)

    def snapshot(self):
        with closing(self.app.state.repository.connect()) as db:
            return {r[0]: [tuple(row) for row in db.execute('SELECT * FROM '+r[0])]
                    for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}

    def test_remote_restart_once_freezes_other_writes_and_keeps_all_data(self):
        before=self.snapshot();command=self.command()
        self.assertTrue(self.client.get('/api/server/status').json()['available'])
        for _ in range(2):
            response=self.client.post('/api/server/restart', json=command)
            self.assertEqual(response.status_code, 202, response.text)
        self.assertEqual(self.shutdowns, [True])
        self.assertEqual(self.client.post('/api/server/restart', json=self.command()).status_code, 409)
        blocked=self.client.put('/api/access/settings', json={'enabled': False})
        self.assertEqual(blocked.status_code,503)
        self.assertEqual(self.snapshot(),before)

    def test_confirmation_instance_support_and_origin_are_required(self):
        for change in [dict(confirmed=False),dict(instance_id=str(uuid4()))]:
            response=self.client.post('/api/server/restart',json={**self.command(),**change})
            self.assertIn(response.status_code,[409,422])
        self.assertEqual(self.client.post('/api/server/restart',json=self.command(),headers={'Origin':'http://evil.example'}).status_code,403)
        self.assertEqual(self.client.post('/api/server/restart',json=self.command(),headers={'Sec-Fetch-Site':'cross-site'}).status_code,403)
        self.app.state.server_control.shutdown=None
        self.assertFalse(self.client.get('/api/server/status').json()['available'])
        self.assertEqual(self.client.post('/api/server/restart',json=self.command()).status_code,409)
        self.assertEqual(self.shutdowns,[])

    def test_busy_queue_update_check_install_and_trial_block_without_maintenance(self):
        updates=self.app.state.updates
        blockers=[patch.object(self.app.state.worker.pending,'unfinished_tasks',1),
                  patch.object(updates,'checking',True),patch.object(updates,'startup_pending',True),
                  patch.object(updates,'trial',True),patch.object(Updates,'installing',new_callable=PropertyMock,return_value=True)]
        for blocker in blockers:
            with blocker:
                self.assertIn(self.client.post('/api/server/restart',json=self.command()).status_code,[409,503])
            self.assertFalse(self.app.state.server_control.restarting)
        self.assertEqual(self.shutdowns,[])

    def test_database_active_job_blocks_even_if_not_in_worker_queue(self):
        cut=self.client.get('/api/workspace').json()['id']
        for table in ('jobs','assistance_jobs'):
            with closing(self.app.state.repository.connect()) as db:
                columns='id,cut_id,data' + (',kind' if table=='assistance_jobs' else '')
                values=[str(uuid4()),cut,json.dumps({'status':'queued'})]+(['vision'] if table=='assistance_jobs' else [])
                db.execute('INSERT INTO '+table+' ('+columns+') VALUES ('+','.join('?' for _ in values)+')',values);db.commit()
            self.assertEqual(self.client.post('/api/server/restart',json=self.command()).status_code,409)
            with closing(self.app.state.repository.connect()) as db:
                db.execute('DELETE FROM '+table);db.commit()
        self.assertEqual(self.shutdowns,[])

    def test_lan_password_and_csrf_protect_restart_and_status(self):
        self.app.state.access.set_password('restart-test-password')
        self.assertEqual(self.client.get('/api/server/status').status_code,401)
        self.assertEqual(self.client.post('/api/server/restart',json=self.command()).status_code,401)
        login=self.client.post('/api/access/login',json={'password':'restart-test-password'})
        self.assertEqual(login.status_code,200)
        self.assertEqual(self.client.post('/api/server/restart',json=self.command()).status_code,403)
        response=self.client.post('/api/server/restart',json=self.command(),headers={'X-CSRF-Token':login.json()['csrf'],'Origin':'http://mac.local:8767'})
        self.assertEqual(response.status_code,202,response.text)
        self.assertEqual(self.shutdowns,[True])

    def test_lan_ip_is_actual_destination_not_forwarded_headers_or_arbitrary_private_ip(self):
        app=self.app
        async def destination(scope,receive,send):
            if scope['type']=='http':scope={**scope,'server':('203.0.113.96',8767)}
            await app(scope,receive,send)
        with TestClient(destination,base_url='http://203.0.113.96:8767',client=('203.0.113.40',5001)) as pc:
            self.assertEqual(pc.get('/api/server/status').status_code,200)
            for host in ['evil.example','203.0.113.97','203.0.113.105','203.0.113.96:bad','203.0.113.96:8767@evil']:
                self.assertEqual(pc.get('/api/server/status',headers={'Host':host,'X-Forwarded-Host':'203.0.113.96'}).status_code,400,host)
        # Loopback-only mode must not gain LAN destination exceptions.
        with tempfile.TemporaryDirectory() as d:
            app=create_app(d)
            with TestClient(destination,base_url='http://203.0.113.96:8767') as pc:
                self.assertEqual(pc.get('/api/server/status').status_code,400)

    def test_lan_links_refresh_on_status_without_changing_access_policy(self):
        self.app.state.access.hosts_provider=lambda:['mac.local','203.0.113.96']
        with TestClient(self.app,base_url='http://127.0.0.1:8767',client=('127.0.0.1',5000)) as local:
            self.assertIn('http://203.0.113.96:8767/',local.get('/api/access/status').json()['lan_urls'])
            self.app.state.access.hosts_provider=lambda:['mac.local','203.0.113.97']
            links=local.get('/api/access/status').json()['lan_urls']
            self.assertIn('http://203.0.113.97:8767/',links)
            self.assertNotIn('http://203.0.113.96:8767/',links)
        self.assertEqual(self.client.get('/api/access/status').json()['lan_urls'],[])

class RuntimeRestartTests(unittest.TestCase):
    def test_both_launchers_restart_twice_preserve_archive_port_and_exit_on_terminate(self):
        import os
        import socket
        import subprocess
        import sys
        import time
        import urllib.request
        from scripts.backup_workspace import database_report
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        for module in ('scripts.serve','scripts.guided_server'):
            with self.subTest(module=module), tempfile.TemporaryDirectory() as directory:
                with socket.socket() as sock:
                    sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
                base=f'http://127.0.0.1:{port}'
                env=dict(os.environ)
                for key in ('MINIMAX_STARTUP_PENDING','MINIMAX_STARTUP_TOKEN','MINIMAX_UPDATE_ROOT','MINIMAX_TRIAL'):
                    env.pop(key,None)
                # A managed child has already been accepted by its supervisor
                # before a user requests restart. That acceptance must survive.
                if module=='scripts.guided_server':
                    env.update(MINIMAX_STARTUP_PENDING='1',MINIMAX_STARTUP_TOKEN='synthetic-restart-token',
                               MINIMAX_UPDATE_ROOT=directory+'/install')
                command=[sys.executable,'-m',module,'--data-dir',directory+'/data','--port',str(port)]
                if module.endswith('guided_server'):command.append('--no-browser')
                def request(path,payload=None,headers=None):
                    req=urllib.request.Request(base+path,data=None if payload is None else json.dumps(payload).encode(),
                        headers={'Content-Type':'application/json',**(headers or {})})
                    with opener.open(req,timeout=2) as response:return json.load(response)
                process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
                try:
                    def wait_new(previous=None):
                        deadline=time.monotonic()+12
                        while time.monotonic()<deadline:
                            if process.poll() is not None:self.fail(process.stdout.read().decode())
                            try:
                                state=request('/api/server/status')
                                if state['instance_id']!=previous:return state
                            except OSError:pass
                            time.sleep(.1)
                        self.fail('Runtime did not start/restart')
                    state=wait_new()
                    if module.endswith('guided_server'):
                        request('/api/updates/accept-startup',{}, {'X-H3-Startup':'synthetic-restart-token'})
                        state=request('/api/server/status');self.assertFalse(state['busy'])
                    cut=request('/api/workspace')
                    before=database_report(Path(directory)/'data/workspace.sqlite3')
                    for _ in range(2):
                        instance=state['instance_id']
                        admitted=request('/api/server/restart',dict(command_id=str(uuid4()),instance_id=instance,confirmed=True))
                        self.assertTrue(admitted['restarting'])
                        state=wait_new(instance)
                        self.assertTrue(state['available']);self.assertFalse(state['busy'])
                        self.assertEqual(request('/api/workspace'),cut)
                        self.assertEqual(database_report(Path(directory)/'data/workspace.sqlite3'),before)
                finally:
                    process.terminate()
                    try:output=process.communicate(timeout=6)[0]
                    except subprocess.TimeoutExpired:
                        process.kill();output=process.communicate()[0];self.fail('Graceful termination failed')
                self.assertNotIn(b'Traceback',output,output.decode())
