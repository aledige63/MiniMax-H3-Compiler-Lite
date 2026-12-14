"""Cestino definitivo: piano verificabile, conservazione e pulizia ripetibile."""
import hashlib
import json
import os
import stat
from contextlib import closing
from pathlib import PurePosixPath

from app.store import StoreError, digest
from app.subjects import draft_subject_numbers

if os.name == 'nt':
    from app.windows_files import remove_managed_file
else:
    def remove_managed_file(root, folder, name, expected_sha):
        directory = os.open(root / folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            file = os.open(name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
            with os.fdopen(file, 'rb') as source:
                if not stat.S_ISREG(os.fstat(source.fileno()).st_mode):
                    return False
                if hashlib.file_digest(source, 'sha256').hexdigest() != expected_sha:
                    return False
                os.unlink(name, dir_fd=directory)
                return True
        finally:
            os.close(directory)


def strings(value):
    if isinstance(value,dict):
        for key,item in value.items():yield key;yield from strings(item)
    elif isinstance(value,(list,tuple)):
        for item in value:yield from strings(item)
    elif isinstance(value,str):
        yield value
        if value.startswith(('{','[')):
            try:yield from strings(json.loads(value))
            except (ValueError,RecursionError):pass


def managed_files(table,row):
    result=[(row['relative_path'],row['sha256'])]
    if table=='audio_media':result.append((row['preview_path'],row['preview_sha256']))
    elif table=='video_media':
        data=json.loads(row['data'])
        result.extend((data[key+'_path'],data[key+'_sha256']) for key in ['poster','tail'])
    return result


class ArchiveOperations:
    def _purge_plan(self,db,selection):
        rows={name:[dict(r) for r in db.execute('SELECT * FROM "'+name+'" ORDER BY rowid')] for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()}
        projects={p['id']:p for p in rows['projects']};scenes={s['id']:s for s in rows['scenes']}
        all_cuts={c['id']:c for c in rows['cuts']}
        trashed_cuts={id for id,c in all_cuts.items() if json.loads(c['data']).get('trashed')}
        selected_projects=set();selected_scenes=set()
        selected_cuts=set()
        library_item=None;selected_references=set();selected_units=set()
        if selection.scope.startswith('library_'):
            project_id=str(selection.project_id);id=str(selection.resource_id)
            if project_id not in projects:raise StoreError('not_found','Progetto della libreria non trovato.',404)
            kind='picture' if selection.scope=='library_picture' else 'unit'
            table='project_references' if kind=='picture' else 'project_units'
            library_item=next((r for r in rows[table] if r['id']==id and r['project_id']==project_id),None)
            if library_item is None:raise StoreError('not_found','Riferimento non trovato nella libreria del progetto.',404)
            if not any(r['project_id']==project_id and r['kind']==kind and r['reference_id']==id for r in rows['library_trash']):
                raise StoreError('not_trashed','Sposta prima il riferimento nel cestino della libreria.',409)
            (selected_references if kind=='picture' else selected_units).add(id)
        elif selection.project_id is not None:
            raise StoreError('invalid_input','Il progetto della libreria va indicato solo per immagini e Subject.',422)
        elif selection.scope=='trash':
            if selection.resource_id is not None:raise StoreError('invalid_input','Il cestino completo non richiede un elemento singolo.',422)
            selected_projects={id for id,p in projects.items() if p['trashed']}
            selected_scenes={id for id,s in scenes.items() if s['trashed'] or s['project_id'] in selected_projects}
            selected_cuts=trashed_cuts
        elif selection.scope=='cut':
            id=str(selection.resource_id)
            if id not in all_cuts:raise StoreError('not_found','Cut non trovato.',404)
            if id not in trashed_cuts:raise StoreError('not_trashed','Sposta prima il cut nel cestino.',409)
            selected_cuts={id}
        else:
            source=projects if selection.scope=='project' else scenes;id=str(selection.resource_id)
            if id not in source:raise StoreError('not_found','Elemento del cestino non trovato.',404)
            if not source[id]['trashed']:raise StoreError('not_trashed','Sposta prima l’elemento nel cestino.',409)
            if selection.scope=='project':
                selected_projects={id};selected_scenes={sid for sid,s in scenes.items() if s['project_id']==id}
            else:selected_scenes={id}
        cuts=selected_cuts|{c['id'] for c in rows['cuts'] if c['scene_id'] in selected_scenes}
        references=selected_references|{r['id'] for r in rows['project_references'] if r['project_id'] in selected_projects}
        units=selected_units|{u['id'] for u in rows['project_units'] if u['project_id'] in selected_projects}
        versions={v['id'] for v in rows['versions'] if v['cut_id'] in cuts}
        removed=set(cuts)|selected_scenes|selected_projects|references|versions|units
        commands={r['id'] for r in rows['commands'] if r['resource_id'] in removed or
                  (r['operation']=='create_cut' and json.loads(r['result'])['value']['id'] in cuts)}
        def deleted(table,row):
            if table=='projects':return row['id'] in selected_projects
            if table=='scenes':return row['id'] in selected_scenes
            if table=='cuts':return row['id'] in cuts
            if table in {'versions','jobs','approvals','assistance_jobs','cut_outputs'}:return row['cut_id'] in cuts
            if table=='project_references':return row['id'] in references
            if table=='project_units':return row['id'] in units
            if table=='project_camera_presets':return row['project_id'] in selected_projects
            if table=='library_trash':return row['project_id'] in selected_projects or (
                library_item and row['project_id']==str(selection.project_id) and row['reference_id']==str(selection.resource_id)
                and row['kind']==('picture' if selected_references else 'unit'))
            if table=='reference_proxies':return row['reference_id'] in references
            if table=='scene_subjects':return row['scene_id'] in selected_scenes or row['unit_id'] in selected_units
            if table=='version_subjects':return row['version_id'] in versions
            if table=='commands':return row['id'] in commands
            return False
        involved=set();retained=set();blockers=[];unknown=False
        for table,items in rows.items():
            if table in {'media','audio_media','video_media','sessions','pending_file_deletions','assistance_cache'}:continue
            for row in items:
                tokens=set(strings(row))
                if deleted(table,row):involved|=tokens
                else:
                    retained|=tokens
                    dependencies=tokens
                    if library_item and table=='cuts':
                        # Old bookkeeping may outlive removal from the draft.
                        # Inspect actual draft uses, including numbers in prose,
                        # dialogue, focus and guides, using scene-local UUIDs.
                        state=json.loads(row['data']);data=state.get('draft_input',{})
                        state={k:v for k,v in state.items() if k not in {
                            'unit_bindings','unit_revisions','reference_revisions','media_bindings','proxy_bindings','legacy_picture_ids'}}
                        dependencies=set(strings(state))
                        numbers=draft_subject_numbers(data)
                        dependencies|={r['unit_id'] for r in rows['scene_subjects'] if r['scene_id']==row['scene_id'] and r['subject'] in numbers}
                        bindings=json.loads(row['data']).get('unit_bindings',{})
                        dependencies|={identity for n,identity in bindings.items() if n.isdecimal() and int(n) in numbers}
                    if library_item and selected_units and table in {'versions','jobs'}:
                        history=json.loads(row['data']);owner=all_cuts.get(row['cut_id'])
                        source=history.get('input_snapshot' if table=='versions' else 'input') or {}
                        numbers=draft_subject_numbers(source)
                        if table=='versions':
                            numbers|=draft_subject_numbers({'request':history.get('text','')})
                            bindings={str(r['subject']):r['unit_id'] for r in rows['version_subjects'] if r['version_id']==row['id']}
                        else:bindings=history.get('unit_snapshot') or {}
                        for n in numbers:
                            if str(n) in bindings:dependencies.add(bindings[str(n)])
                            elif owner:dependencies|={r['unit_id'] for r in rows['scene_subjects'] if r['scene_id']==owner['scene_id'] and r['subject']==n}
                    guarded={'cuts','versions','jobs','project_units'}|({'assistance_jobs','version_subjects','project_references'} if library_item else set())
                    if table in guarded and dependencies & removed:
                        owner=next((c for c in rows['cuts'] if c['id']==(row['id'] if table=='cuts' else row.get('cut_id'))),None)
                        if table=='version_subjects':
                            version=next((v for v in rows['versions'] if v['id']==row['version_id']),None)
                            owner=all_cuts.get(version['cut_id']) if version else None
                        label=f"Cut {owner['number']} · {owner['title']}" if owner else 'Un riferimento della libreria'
                        if library_item:
                            if owner:label=f"Scena {scenes[owner['scene_id']]['number']} · {scenes[owner['scene_id']]['title']} / "+label
                            elif table in {'project_units','project_references'}:label=json.loads(row['data']).get('name') or label
                            blockers.append('Il riferimento è ancora usato da «'+label+'». Conserva la sorgente oppure rimuovi prima gli utilizzi che non vuoi conservare.')
                        else:blockers.append(label+' conserva un collegamento alla sorgente da eliminare. Mantieni la sorgente oppure includi nel cestino anche gli elementi dipendenti che non vuoi conservare.')
                    if table=='versions' and not json.loads(row['data']).get('input_snapshot'):unknown=True
                    if library_item and table=='versions' and not json.loads(row['data']).get('input_snapshot'):
                        owner=all_cuts.get(row['cut_id'])
                        if owner and scenes[owner['scene_id']]['project_id']==str(selection.project_id):
                            blockers.append('Una versione storica del progetto non ha uno snapshot completo: impossibile verificare tutti gli utilizzi del riferimento.')
        for table in ['jobs','assistance_jobs']:
            if any(json.loads(row['data'])['status'] in {'queued','running'} for row in rows[table]):blockers.append('Attendi il termine dei lavori in coda prima della cancellazione definitiva.')
        media=[];files=[];retained_media=0
        for table in ['media','audio_media','video_media']:
            for row in rows[table]:
                if not {row['id'],row['sha256']} & involved:continue
                if unknown or {row['id'],row['sha256']} & retained:retained_media+=1;continue
                media.append((table,row['id']));files.extend(managed_files(table,row))
        if not cuts and not selected_projects and not selected_scenes and not library_item:blockers.append('Il cestino selezionato è vuoto.')
        # L'impronta include revisioni, completamenti di job, versioni e ricevute;
        # le sessioni LAN non modificano il contenuto del piano.
        fingerprint=digest({table:items for table,items in rows.items() if table!='sessions'})
        plan=dict(selection=selection.model_dump(mode='json'),plan_hash=digest([fingerprint,selection.model_dump(mode='json')]),
            projects=len(selected_projects),scenes=len(selected_scenes),cuts=len(cuts),versions=len(versions),
            media_to_remove=len(media),files_to_remove=len(set(files)),media_retained=retained_media,
            warnings=['Media conservati per prudenza: esistono versioni storiche senza snapshot completo.'] if unknown else [],
            blockers=list(dict.fromkeys(blockers)),labels=[projects[id]['name'] for id in sorted(selected_projects)]+[f"Scena {scenes[id]['number']} · {scenes[id]['title']}" for id in sorted(selected_scenes) if scenes[id]['project_id'] not in selected_projects])
        plan['labels'] += [f"{scenes[cut['scene_id']]['title']} / Cut {cut['number']} · {cut['title']}"
                           for cut in rows['cuts'] if cut['id'] in selected_cuts and cut['scene_id'] not in selected_scenes]
        if library_item:
            plan.update(pictures=len(selected_references),subjects=len(selected_units))
            plan['labels'].append(('Immagine' if selected_references else 'Subject')+' · '+(json.loads(library_item['data']).get('name') or library_item['id']))
        return plan,dict(projects=selected_projects,scenes=selected_scenes,cuts=cuts,references=references,removed=removed,
                         units=selected_units,library_item=library_item,commands=commands,media=media,files=list(set(files)))

    def purge_preview(self,selection):
        with closing(self.connect()) as db:
            db.execute('BEGIN');return self._purge_plan(db,selection)[0]

    def purge(self,command):
        payload_hash=digest(command.model_dump(mode='json'))
        with self.transaction() as db:
            old=db.execute('SELECT * FROM commands WHERE id=?',(str(command.command_id),)).fetchone()
            if old:
                if old['operation']!='purge' or old['payload_hash']!=payload_hash:raise StoreError('command_conflict','Il comando è già stato usato con dati diversi.')
                result=json.loads(old['result'])
            else:
                plan,work=self._purge_plan(db,command.selection)
                if plan['plan_hash']!=command.plan_hash:raise StoreError('purge_stale','Il contenuto del cestino è cambiato. Riapri l’anteprima prima di confermare.',409)
                if plan['blockers']:raise StoreError('purge_blocked',' '.join(plan['blockers']),409)
                def delete_in(table,column,values):
                    for value in values:db.execute(f'DELETE FROM {table} WHERE {column}=?',(value,))
                for version in work['removed']:db.execute('DELETE FROM version_subjects WHERE version_id=?',(version,))
                delete_in('scene_subjects','scene_id',work['scenes'])
                for table in ['cut_outputs','approvals','assistance_jobs','jobs','versions']:delete_in(table,'cut_id',work['cuts'])
                delete_in('commands','id',work['commands']);delete_in('cuts','id',work['cuts'])
                delete_in('reference_proxies','reference_id',work['references'])
                if work['library_item']:
                    kind='picture' if command.selection.scope=='library_picture' else 'unit'
                    db.execute('DELETE FROM library_trash WHERE project_id=? AND kind=? AND reference_id=?',
                        (str(command.selection.project_id),kind,str(command.selection.resource_id)))
                    affected={r[0] for id in work['units'] for r in db.execute('SELECT scene_id FROM scene_subjects WHERE unit_id=?',(id,))}
                    delete_in('scene_subjects','unit_id',work['units'])
                    delete_in('project_units','id',work['units'])
                    delete_in('project_references','id',work['references'])
                    for scene in affected:db.execute('UPDATE scenes SET revision=revision+1 WHERE id=?',(scene,))
                    from app.repository import now
                    db.execute('UPDATE projects SET revision=revision+1,updated_at=? WHERE id=?',(now(),str(command.selection.project_id)))
                for table in ['project_units','project_references']:delete_in(table,'project_id',work['projects'])
                delete_in('scenes','id',work['scenes']);delete_in('projects','id',work['projects'])
                for table,id in work['media']:db.execute(f'DELETE FROM {table} WHERE id=?',(id,))
                for relative,sha in work['files']:db.execute('INSERT OR IGNORE INTO pending_file_deletions VALUES (?,?)',(relative,sha))
                db.execute('DELETE FROM assistance_cache')
                default=db.execute("SELECT value FROM settings WHERE key='default_cut'").fetchone()
                if default and default[0] in work['cuts']:db.execute("DELETE FROM settings WHERE key='default_cut'")
                result=dict(projects=plan['projects'],scenes=plan['scenes'],cuts=plan['cuts'],versions=plan['versions'],files_scheduled=plan['files_to_remove'],media_retained=plan['media_retained'],removed_ids=sorted(work['removed']))
                if work['library_item']:result.update(pictures=plan['pictures'],subjects=plan['subjects'])
                db.execute('INSERT INTO commands VALUES (?,?,?,?,?)',(str(command.command_id),'purge','trash',payload_hash,json.dumps(result)))
        self.cleanup_files()
        with closing(self.connect()) as db:result['pending_files']=db.execute('SELECT count(*) FROM pending_file_deletions').fetchone()[0]
        return result

    def cleanup_files(self):
        """Ogni voce proviene da una cancellazione già confermata e registrata."""
        with self.transaction() as db:
            live={path for table in ['media','audio_media','video_media'] for row in db.execute('SELECT * FROM '+table) for path,_ in managed_files(table,row)}
            for row in db.execute('SELECT * FROM pending_file_deletions').fetchall():
                relative=row['relative_path'];parts=PurePosixPath(relative).parts
                if relative in live:
                    db.execute('DELETE FROM pending_file_deletions WHERE relative_path=?',(relative,));continue
                if len(parts)!=2 or parts[0] not in {'media','audio','video'} or parts[1] in {'.','..'}:continue
                try:
                    removed = remove_managed_file(self.directory, *parts, row['sha256'])
                except FileNotFoundError:db.execute('DELETE FROM pending_file_deletions WHERE relative_path=?',(relative,))
                except OSError:pass
                else:
                    if removed:
                        db.execute('DELETE FROM pending_file_deletions WHERE relative_path=?',(relative,))
