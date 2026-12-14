"""Update trust boundaries and failure paths: synthetic packages/archives only."""
import hashlib
import io
import json
import stat
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4, UUID
from fastapi.testclient import TestClient
from app.api import create_app

from app.contracts import UpdateInstallCommand
from app.update_packages import (DOWNLOADS, RELEASES, GithubReleases, UpdateError, extract_package, safe_url, version)
from scripts.update_runtime import Installation, Supervisor, atomic_json
import test_m3 as m3


def package(extra=None, *, target='windows-x64', manifest_changes=None):
    payload={name:b'# synthetic runtime\n' for name in ['start.py','requirements.lock','requirements-asr.txt','scripts/launcher.py',
        'scripts/guided_server.py','scripts/update_runtime.py','app/api.py','app/updates.py','app/static/index.html']}
    payload['VERSION']=b'1.5.1\n'
    manifest={'version':'1.5.1','platform':target,'update_protocol':1,'database_schema':8,
              'files':{n:{'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()} for n,b in payload.items()}}
    manifest.update(manifest_changes or {})
    payload['release-manifest.json']=json.dumps(manifest).encode()
    payload.update(extra or {})
    filename=f'MiniMax-H3-Compiler-Lite-1.5.1-{target}.zip'
    content=io.BytesIO()
    with zipfile.ZipFile(content,'w',zipfile.ZIP_DEFLATED) as z:
        for n,b in payload.items():z.writestr(filename[:-4]+'/'+n,b)
    raw=content.getvalue()
    return raw,dict(version='1.5.1',platform=target,file=filename,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
                    url=DOWNLOADS+'v1.5.1/'+filename,notes='Synthetic release')


class Source(GithubReleases):
    def __init__(self, content=None, offer=None):
        self.raw,self.offer=(content,offer) if content else package()
        manifest=json.dumps({'version':'1.5.1','protocol':1,'database_schema':8,'packages':{self.offer['platform']:{k:self.offer[k] for k in ['file','bytes','sha256']}}}).encode()
        self.manifest=manifest;self.calls=[];self.entered=threading.Event();self.release=threading.Event();self.release.set()
        self.latest={'tag_name':'v1.5.1','draft':False,'prerelease':False,'body':'New features','assets':[
            {'name':'UPDATE-MANIFEST.json','size':len(manifest),'digest':'sha256:'+hashlib.sha256(manifest).hexdigest(),
             'browser_download_url':DOWNLOADS+'v1.5.1/UPDATE-MANIFEST.json'},
            {'name':self.offer['file'],'size':len(self.raw),'digest':'sha256:'+self.offer['sha256'],'browser_download_url':self.offer['url']}]}
    def read(self,url,limit,destination=None,progress=None):
        self.calls.append(url)
        if destination:
            self.entered.set();self.release.wait(timeout=5);Path(destination).write_bytes(self.raw);return len(self.raw)
        return json.dumps(self.latest).encode() if url==RELEASES else self.manifest


class PackageTests(unittest.TestCase):
    def test_explicit_stable_discovery_checks_both_github_digests(self):
        s=Source();offer=s.discover('1.5.0','windows-x64');self.assertEqual(offer['sha256'],s.offer['sha256']);self.assertEqual(len(s.calls),2)
        for asset in s.latest['assets']:
            before=asset['digest'];asset['digest']='sha256:'+'0'*64
            with self.assertRaises(UpdateError):s.discover('1.5.0','windows-x64')
            asset['digest']=before
        s.latest.update(tag_name='v1.1.1');s.calls=[];self.assertIsNone(s.discover('1.5.0','windows-x64'));self.assertEqual(len(s.calls),1)

    def test_strict_versions_targets_protocol_and_drafts(self):
        for value in ['v1.5.1','1.5','1.5.1rc1','01.5.1','1.5.1/../../','1.5.1١']:
            with self.assertRaises(UpdateError):version(value)
        for key in ['draft','prerelease']:
            s=Source();s.latest[key]=True
            with self.assertRaises(UpdateError):s.discover('1.5.0','windows-x64')
        s=Source()
        with self.assertRaises(UpdateError):s.discover('1.5.0','macos-arm64')
        for field,value in [('protocol',2),('database_schema',9),('version','1.6.0')]:
            s=Source();m=json.loads(s.manifest);m[field]=value;s.manifest=json.dumps(m).encode();s.latest['assets'][0]['digest']='sha256:'+hashlib.sha256(s.manifest).hexdigest()
            with self.assertRaises(UpdateError):s.discover('1.5.0','windows-x64')

    def test_urls_cannot_redirect_to_local_http_credentials_or_other_repositories(self):
        for url in ['http://github.com/x','https://127.0.0.1/x','https://github.com/other/project/releases/download/v1/x',
                    'https://user:pass@github.com/'+ 'aledige63/MiniMax-H3-Compiler-Lite/releases/download/v1/x',
                    'https://github.com:444/aledige63/MiniMax-H3-Compiler-Lite/releases/download/v1/x']:
            with self.assertRaises(UpdateError):safe_url(url,redirect=True)
        self.assertEqual(safe_url(RELEASES),RELEASES)
        self.assertEqual(safe_url('https://release-assets.githubusercontent.com/file?signature=synthetic',redirect=True),
                         'https://release-assets.githubusercontent.com/file?signature=synthetic')
        s=Source();s.latest['assets'][1]['browser_download_url']='https://example.com/payload'
        with self.assertRaises(UpdateError):s.discover('1.5.0','windows-x64')

    def test_both_platforms_extract_only_after_all_hashes_pass_and_preserve_archive(self):
        for target in ['windows-x64','macos-arm64']:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);raw,offer=package(target=target);archive=root/'download.zip';archive.write_bytes(raw)
                extract_package(archive,root/'new',offer)
                self.assertEqual((root/'new/VERSION').read_text(),'1.5.1\n');self.assertEqual(archive.read_bytes(),raw)
                with self.assertRaises(UpdateError):extract_package(archive,root/'new',offer)

    def test_unsafe_duplicate_private_symlink_and_corrupt_entries_are_rejected_before_extracting(self):
        for name in ['../escape','/absolute','data/workspace.sqlite3','.venv/bin/python','app/../../escape','scripts\\evil.py','CON','evil:stream','trim.','VERSION']:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);raw,offer=package({name:b'evil'});archive=root/'p.zip';archive.write_bytes(raw)
                with self.assertRaises((UpdateError,zipfile.BadZipFile)):extract_package(archive,root/'new',offer)
                self.assertFalse((root/'new').exists(),name)
        for change in [{'platform':'macos-arm64'},{'update_protocol':2},{'database_schema':9}]:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);raw,offer=package(manifest_changes=change);archive=root/'p.zip';archive.write_bytes(raw)
                with self.assertRaises(UpdateError):extract_package(archive,root/'new',offer)
                self.assertFalse((root/'new').exists())
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);raw,offer=package();archive=root/'p.zip';archive.write_bytes(raw+b'wrong')
            with self.assertRaises(UpdateError):extract_package(archive,root/'new',offer)
            self.assertFalse((root/'new').exists())


class UpdateApiTests(unittest.TestCase):
    tearDown=m3.M3ApiTests.tearDown
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.fake=m3.VisionClient()
        self.app=create_app(self.temp.name,self.fake)
        self.client=TestClient(self.app,base_url='http://127.0.0.1:8767',client=('127.0.0.1',5000));self.client.__enter__()
        self.cut=self.view()['id']
    view=m3.M3ApiTests.view;command=m3.M3ApiTests.command

    def configure(self):
        self.code=Path(self.temp.name)/'synthetic-code';self.code.mkdir();(self.code/'VERSION').write_text('1.5.0\n')
        u=self.app.state.updates;u.root=self.code;u.installation=Installation(self.code);u.managed=True;u.shutdown=lambda:None
        u.source=Source();u.setup_override=lambda path:None;return u

    def test_loading_status_does_not_check_network_or_modify_cuts_unmanaged_install_rejected(self):
        u=self.app.state.updates;u.source=Source();u.current_version='1.5.0';before=self.view()
        value=self.client.get('/api/updates/status').json();self.assertFalse(value['can_install']);self.assertEqual(u.source.calls,[])
        self.assertEqual(self.view(),before)
        with patch('app.updates.target_platform',return_value='windows-x64'):
            checked=self.client.post('/api/updates/check',json={'command_id':str(uuid4())})
        self.assertEqual(checked.status_code,200);offer=checked.json()['offer']
        response=self.client.post('/api/updates/install',json=dict(command_id=str(uuid4()),offer_id=offer['offer_id'],version=offer['version']))
        self.assertEqual(response.status_code,409);self.assertEqual(self.fake.calls,0);self.assertEqual(self.fake.chat_calls,0)

    def test_active_jobs_block_before_download_and_leave_local_metadata_and_input_intact(self):
        u=self.configure();before=self.view()
        u.offer=dict(u.source.offer,offer_id=str(uuid4()))
        with patch('app.api.UpdateInstallCommand',wraps=UpdateInstallCommand):
            command=UpdateInstallCommand(command_id=uuid4(),offer_id=UUID(u.offer['offer_id']),version='1.5.1')
            with self.assertRaises(Exception) as caught:u.install(command,inference_busy=True)
        self.assertIn('Attendi',str(caught.exception));self.assertFalse(u.installation.directory.exists());self.assertEqual(u.source.calls,[])
        self.assertEqual(self.view(),before)

    def test_download_freezes_writes_is_idempotent_and_late_fields_are_not_lost(self):
        u=self.configure();u.source.release.clear();u.offer=dict(u.source.offer,offer_id=str(uuid4()));before=self.view()
        command=dict(command_id=str(uuid4()),offer_id=u.offer['offer_id'],version='1.5.1')
        response=self.client.post('/api/updates/install',json=command);self.assertEqual(response.status_code,202,response.text)
        self.assertTrue(u.source.entered.wait(2))
        denied=self.client.put(f'/api/cuts/{self.cut}/draft',json=self.command(input=before['draft_input']))
        self.assertEqual(denied.status_code,503);self.assertEqual(self.view(),before)
        repeated=self.client.post('/api/updates/install',json=command);self.assertEqual(repeated.status_code,202,repeated.text)
        self.assertEqual(len(u.source.calls),1)
        u.source.release.set();u.thread.join(3)
        self.assertEqual(u.installation.state()['phase'],'restart');self.assertEqual(self.view(),before)
        self.assertEqual(self.fake.calls,0);self.assertEqual(self.fake.chat_calls,0)

    def test_preparation_failure_reopens_writes_without_shutting_down_or_touching_description(self):
        u=self.configure();shutdown=[];u.shutdown=lambda:shutdown.append(True)
        u.source.raw=b'bad checksum';u.offer=dict(u.source.offer,offer_id=str(uuid4()));before=self.view()
        command=UpdateInstallCommand(command_id=uuid4(),offer_id=UUID(u.offer['offer_id']),version='1.5.1')
        u.install(command);u.thread.join(3)
        self.assertEqual(u.installation.state()['phase'],'failed');self.assertFalse(shutdown);self.assertEqual(self.view(),before)
        self.assertFalse(u.installing)

    def test_startup_admission_requires_private_nonce_and_blocks_even_login_mutations(self):
        u=self.app.state.updates;u.token='test-nonce';u.startup_pending=True
        self.assertEqual(self.client.post('/api/access/login',json={'password':'wrong'}).status_code,503)
        self.assertEqual(self.client.post('/api/updates/accept-startup',headers={'x-h3-startup':'wrong'}).status_code,503)
        response=self.client.get('/api/updates/readiness',headers={'x-h3-startup':'test-nonce'});self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['schema'],8)
        self.assertEqual(self.client.post('/api/updates/accept-startup',headers={'x-h3-startup':'test-nonce'}).status_code,200)
        self.assertFalse(u.startup_pending)


class Process:
    def __init__(self):self.returncode=None;self.terminated=False
    def poll(self):return self.returncode
    def terminate(self):self.returncode=0;self.terminated=True
    def kill(self):self.terminate()
    def wait(self,timeout=None):return self.returncode


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        import test_backup_workspace as backup
        self.fixture=backup.BackupTests();self.fixture.setUp();self.fixture.db.close()
        self.addCleanup(self.fixture.tearDown)
        self.fixture.data=self.fixture.data.resolve();self.fixture.media=self.fixture.media.resolve()
        self.code=self.fixture.project.resolve();(self.code/'VERSION').write_text('1.5.0\n')
        self.install=Installation(self.code);self.install.initialize();self.tx=uuid4().hex
        self.candidate=self.code/'.updates/releases'/uuid4().hex;self.candidate.mkdir(parents=True);(self.candidate/'VERSION').write_text('1.5.1\n')
        self.install.write(phase='restart',transaction=self.tx,data=str(self.fixture.data.resolve()),
                           previous_code='.',candidate_code=str(self.candidate.relative_to(self.code)),target_version='1.5.1')
        self.calls=[];self.accepted=[]
        def spawn(code,data,port,token,trial):
            child=Process();self.calls.append(dict(code=code,data=data,port=port,token=token,trial=trial,process=child));return child
        self.supervisor=Supervisor(self.install,self.fixture.data,18765,lambda _:None,spawn=spawn,
            readiness=lambda *args:None,accept=lambda *args:self.accepted.append(args))

    def report(self):
        from scripts.backup_workspace import database_report
        return database_report(self.fixture.data/'workspace.sqlite3')

    def test_backup_trial_promotion_and_commit_keep_all_original_values_and_old_code(self):
        before=self.report();original=self.fixture.media.read_bytes()
        child=self.supervisor.apply()
        self.assertEqual(self.install.current(),self.candidate);self.assertEqual(self.install.state()['phase'],'complete')
        self.assertEqual(self.report(),before);self.assertEqual(self.fixture.media.read_bytes(),original)
        self.assertTrue(self.code.is_dir());self.assertEqual(len(self.calls),2);self.assertTrue(self.calls[0]['trial'])
        self.assertNotEqual(self.calls[0]['data'],self.fixture.data);self.assertEqual(self.calls[1]['data'],self.fixture.data)
        self.assertTrue(self.calls[0]['process'].terminated);self.assertIsNone(child.poll())
        self.assertTrue((self.fixture.data.with_name('data.minimax-previous-'+self.tx)/'workspace.sqlite3').exists())

    def test_insufficient_space_keeps_original_archive_and_reopens_current_version(self):
        from types import SimpleNamespace
        before=self.report()
        with patch('scripts.update_runtime.shutil.disk_usage',return_value=SimpleNamespace(free=0)):
            self.supervisor.apply()
        self.assertEqual(self.report(),before);self.assertEqual(self.install.current(),self.code)
        self.assertEqual(self.install.state()['phase'],'failed');self.assertEqual(len(self.calls),1)
        self.assertEqual(self.calls[0]['code'],self.code)

    def test_trial_start_failure_never_changes_real_data_and_reopens_old_code(self):
        before=self.report()
        def ready(process,port,token,expected):
            if expected=='1.5.1':raise ValueError('synthetic trial failure')
        self.supervisor.readiness=ready
        child=self.supervisor.apply();self.assertEqual(self.install.current(),self.code)
        self.assertEqual(self.report(),before);self.assertEqual(self.calls[-1]['code'],self.code)
        self.assertEqual(self.install.state()['phase'],'failed');self.assertIsNone(child.poll())

    def test_real_start_failure_restores_original_archive_and_quarantines_failed_data(self):
        import sqlite3
        before=self.report()
        def ready(process,port,token,expected):
            if expected=='1.5.1' and port==18765:
                with sqlite3.connect(self.fixture.data/'workspace.sqlite3') as db:db.execute("UPDATE entries SET value='failed startup changed data'")
                raise ValueError('synthetic actual startup failure')
        self.supervisor.readiness=ready
        self.supervisor.apply();self.assertEqual(self.install.current(),self.code);self.assertEqual(self.report(),before)
        failed=self.fixture.data.with_name('data.minimax-failed-'+self.tx)
        with sqlite3.connect(failed/'workspace.sqlite3') as db:self.assertEqual(db.execute('SELECT value FROM entries').fetchone()[0],'failed startup changed data')
        self.assertEqual(self.calls[-1]['code'],self.code)

    def test_closing_launcher_mid_update_recovers_data_and_does_not_restart_against_user_intent(self):
        before=self.report()
        def interrupt(process,port,token,expected):
            raise KeyboardInterrupt()
        self.supervisor.readiness=interrupt
        with self.assertRaises(KeyboardInterrupt):self.supervisor.apply()
        self.assertEqual(self.report(),before);self.assertEqual(self.install.current(),self.code)
        self.assertEqual(self.install.state()['phase'],'failed');self.assertEqual(len(self.calls),1)
        self.assertTrue(self.calls[0]['process'].terminated)

    def test_interruption_between_directory_renames_recovers_without_overwriting_either_copy(self):
        before=self.report();previous=self.fixture.data.with_name('data.minimax-previous-'+self.tx)
        self.install.write(phase='switching');self.fixture.data.rename(previous)
        self.install.recover(self.fixture.data)
        self.assertEqual(self.report(),before);self.assertEqual(self.install.current(),self.code)
        self.assertEqual(self.install.state()['message'],'update_recovered')

    def test_recovery_refuses_to_rename_an_archive_used_by_another_process(self):
        from app.workspace_lock import workspace_lock,WorkspaceInUse
        import shutil
        previous=self.fixture.data.with_name('data.minimax-previous-'+self.tx);shutil.copytree(self.fixture.data,previous)
        self.install.write(phase='starting');before=self.report()
        with workspace_lock(self.fixture.data):
            with self.assertRaises(WorkspaceInUse):self.install.recover(self.fixture.data)
        self.assertEqual(self.report(),before);self.assertTrue(previous.exists())

    def test_no_automatic_rollback_after_commit_even_when_accept_response_is_lost(self):
        import sqlite3
        def accept(*args):
            with sqlite3.connect(self.fixture.data/'workspace.sqlite3') as db:db.execute("UPDATE entries SET value='new user work after commit'")
            raise OSError('synthetic response lost')
        self.supervisor.accept=accept
        with patch('scripts.update_runtime.time.sleep'):
            with self.assertRaises(RuntimeError):self.supervisor.apply()
        self.assertEqual(self.install.state()['phase'],'complete');self.assertEqual(self.install.current(),self.candidate)
        self.install.recover(self.fixture.data)
        with sqlite3.connect(self.fixture.data/'workspace.sqlite3') as db:self.assertEqual(db.execute('SELECT value FROM entries').fetchone()[0],'new user work after commit')

    def test_failed_download_or_abandoned_preparation_is_recoverable_without_data_mutations(self):
        before=self.report();self.install.write(phase='preparing')
        self.install.recover(self.fixture.data)
        self.assertEqual(self.report(),before);self.assertEqual(self.install.state()['phase'],'failed')
        self.assertEqual(self.install.current(),self.code)

    def test_supervisor_shutdown_stops_only_owned_child_and_restores_signal_handlers(self):
        import signal
        self.install.write(phase='failed')
        original=signal.getsignal(signal.SIGTERM)
        child=Process()
        def wait(timeout=None):
            if child.terminated:return 0
            signal.getsignal(signal.SIGTERM)(signal.SIGTERM,None)
        child.wait=wait
        self.supervisor.spawn_override=lambda *args:child
        self.assertEqual(self.supervisor.run(open_browser=False),0)
        self.assertTrue(child.terminated);self.assertEqual(signal.getsignal(signal.SIGTERM),original)

    def test_tampered_pointer_and_different_data_archive_fail_closed(self):
        atomic_json(self.install.pointer_path,{'path':'../../outside'})
        with self.assertRaises(ValueError):self.install.current()
        self.install.select(self.code);self.install.write(phase='starting',data='/synthetic/other/archive')
        with self.assertRaises(ValueError):self.install.recover(self.fixture.data)


class AdditionalUpdateGuards(unittest.TestCase):
    def test_symlink_and_case_collisions_fail_before_any_payload_is_written(self):
        for mode in ['symlink','case']:
            with tempfile.TemporaryDirectory() as d:
                root=Path(d);raw,offer=package();stream=io.BytesIO(raw)
                with zipfile.ZipFile(stream,'a') as z:
                    prefix=offer['file'][:-4]+'/'
                    if mode=='symlink':
                        entry=zipfile.ZipInfo(prefix+'linked');entry.create_system=3;entry.external_attr=(stat.S_IFLNK|0o777)<<16;z.writestr(entry,'../outside')
                    else:z.writestr(prefix+'version',b'1.5.1\n')
                raw=stream.getvalue();offer.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());archive=root/'p.zip';archive.write_bytes(raw)
                with self.assertRaises(UpdateError):extract_package(archive,root/'new',offer)
                self.assertFalse((root/'new').exists())

    def test_download_size_limit_and_disallowed_redirect_never_write_executable_code(self):
        from app.update_packages import ReleaseRedirect
        with self.assertRaises(UpdateError):
            ReleaseRedirect().redirect_request(None,None,302,'found',{},'http://127.0.0.1/private')
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);raw,offer=package();archive=root/'p.zip';archive.write_bytes(raw)
            with patch('app.update_packages.MAX_EXPANDED',1):
                with self.assertRaises(UpdateError):extract_package(archive,root/'new',offer)
            self.assertFalse((root/'new').exists())

    def test_readiness_does_not_accept_another_service_or_a_wrong_version(self):
        from scripts.update_runtime import ready
        child=Process()
        for reply in [{'token':'other','version':'1.5.1','schema':8},{'token':'nonce','version':'1.5.0','schema':8}]:
            with patch('scripts.update_runtime.control',return_value=reply),patch('scripts.update_runtime.time.sleep'):
                with self.assertRaises(ValueError):ready(child,18765,'nonce','1.5.1',timeout=.001)

    def test_startup_secret_alone_never_allows_ordinary_mutations_or_remote_admission(self):
        from app.api import create_app
        with tempfile.TemporaryDirectory() as d:
            app=create_app(d,m3.VisionClient(),startup_token='private-nonce',startup_pending=True)
            with TestClient(app,base_url='http://127.0.0.1:8767',client=('127.0.0.1',5000)) as client:
                app.state.access.set_password('synthetic-password-value',protect_all=True)
                self.assertEqual(client.get('/api/updates/status').status_code,401)
                self.assertEqual(client.get('/api/updates/readiness',headers={'x-h3-startup':'private-nonce'}).status_code,200)
                self.assertEqual(client.post('/api/projects',json={},headers={'x-h3-startup':'private-nonce'}).status_code,401)
            # A matching nonce received from a LAN peer is never an internal handshake.
        with tempfile.TemporaryDirectory() as d:
            app=create_app(d,m3.VisionClient(),startup_token='private-nonce',startup_pending=True)
            with TestClient(app,base_url='http://127.0.0.1:8767',client=('198.51.100.8',5000)) as client:
                self.assertEqual(client.get('/api/updates/readiness',headers={'x-h3-startup':'private-nonce'}).status_code,403)
                self.assertEqual(client.post('/api/updates/check',json={'command_id':str(uuid4())}).status_code,503)


class OptionalUpdateRuntimeTests(unittest.TestCase):
    def test_existing_asr_dependencies_are_preserved_and_subsequent_start_reuses_the_ready_environment(self):
        from scripts.launcher import setup
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);(root/'requirements.lock').write_text('base-package==1\n')
            (root/'requirements-asr.txt').write_text('-r requirements.lock\nmlx-whisper==0.4.3\nscipy>=1.15,<2\n')
            def create_env(directory):
                python=Path(directory)/('Scripts/python.exe' if __import__('os').name=='nt' else 'bin/python')
                python.parent.mkdir(parents=True);python.write_text('synthetic interpreter')
            with patch('scripts.launcher.venv.EnvBuilder') as builder,patch('scripts.launcher.subprocess.run') as run:
                builder.return_value.create.side_effect=create_env
                interpreter=setup(root,preserve_asr=True)
                install=run.call_args_list[0].args[0]
                self.assertEqual(install[install.index('-r')+1],str(root/'requirements-asr.txt'))
                self.assertTrue((root/'.venv/.minimax-asr-enabled').exists())
                calls=run.call_count
                self.assertEqual(setup(root),interpreter)
                self.assertEqual(run.call_count,calls)
                self.assertFalse(any('transcribe' in str(call) for call in run.call_args_list))
