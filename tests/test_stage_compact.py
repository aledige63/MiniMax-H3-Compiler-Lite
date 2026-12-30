import copy
import hashlib
import unittest

from pydantic import ValidationError

from app.compiler import render
from app.direction import guide_text
from app.domain import CompileInput
from app.interpreter import input_hash, model_context
from app.stage_guides import IMAGE_HEADER, compact_stage_guide
from test_m5 import picture, plan, video
from test_picture_registry import catalogue_input


def stage_input(kind='picture'):
    raw=catalogue_input();raw['request']='<Subject 1> si alza.'
    source='\n'.join([
        IMAGE_HEADER.format(phase='opening'),
        'The red mannequin named "A" stand in for their assigned characters. Their identity, appearance, clothing and environment come from separate references.',
        'Render the assigned characters, not the red mannequin shapes.',
        'The white box represents a sofa in the final scene (about 1.8 m long, 0.80 m wide and 0.44 m tall). Replace it with the intended sofa, consistent with the scene\'s visual style; do not reproduce the white box.',
        'Exclude the floor grid.',
        'Horizontal 16:9 framing, an eye-level view with a 35mm lens: full shot of the character mapped to the red mannequin named "A", from the front, facing the camera.',
        'Pose of the character of the red mannequin named "A": seated upright, with both feet on the floor, sitting on the sofa.',
        'A custom instruction: preserve the blue cushion lettering "HOME".',
    ])
    if kind=='video':
        source=source.replace(IMAGE_HEADER.format(phase='opening'), 'Use the reference video as a combined guide for camera movement and the mapped characters. Follow its timing and evolving framing, and the characters’ positions and orientation.')
        source+='\nOpening: the character mapped to the red mannequin named "A" is outside the frame.\nFrom 0.5s to 3.0s, the character mapped to the red mannequin named "A" moves left and turns 70 degrees.\nFrom 3.0s to 4.5s, the camera dollies in.\nFrom 4.5s to 5.0s, the camera remains stationary.'
    tail='The sofa represented by the white box is additional to the environment supplied by separate references.'
    mappings=[dict(figure='the red mannequin named "A"',subject=1,role='figure' if kind=='picture' else 'motion')]
    reference=picture(id='stage',mappings=mappings,prompt_en=source+'\n'+tail) if kind=='picture' else video(id='v1',role='camera_and_subject_motion',mappings=mappings,prompt_en=source+'\n'+tail)
    if kind=='picture':raw['pictures'].append(reference)
    else:raw['videos']=[reference]
    raw['stage_imports']=[dict(producer=dict(name='Stage'),references={'g':dict(reference_id=reference['id'],kind='image' if kind=='picture' else 'video',source_prompt_sha256=hashlib.sha256(source.encode()).hexdigest())})]
    raw['stage_imports'][0]['request_base'] = dict(source_text=raw['request'], inserted_text=raw['request'],
        request_after_sha256=hashlib.sha256(raw['request'].encode()).hexdigest())
    return raw,reference,source


class StageCompactTests(unittest.TestCase):
    def test_inline_direction_keeps_timing_notes_and_camera_changes_with_a_stage_guide(self):
        from test_inline_direction import plan as inline_plan, block
        raw,ref,_=stage_input()
        raw.update(request='[[regia:c1]] <Subject 1> attende. Dopo due secondi [[regia:c2]] <Subject 1> si alza.',
                   camera_blocks=[block('c1',movement='static'),block('c2',movement='pedestal_up',notes='Fino a quando si ferma.')])
        data=CompileInput.model_validate(raw);before=data.model_dump()
        interpretation=inline_plan([dict(segment_id='r1'),dict(guide_id='picture_3'),dict(action_en='<Subject 1> waits.'),dict(segment_id='r2'),dict(action_en='<Subject 1> stands up.')]).model_copy(update={'camera_notes_en':{'c2':'Until the Subject stops.'}}).interpretation()
        output=render(data,interpretation,'stage-inline').prompt
        self.assertIn('From the first frame, the camera holds a static shot.',output);self.assertIn('After 2 seconds, the camera moves upward in a pedestal move.',output)
        self.assertIn('Until the Subject stops.',output);self.assertEqual(output.split('detailed_description:\n')[1].count('[Shot 1] '),1);self.assertEqual(data.model_dump(),before)

    def test_multiple_exporter_aliases_without_repeated_articles_are_compacted(self):
        raw,ref,source=stage_input()
        raw['active_units'].append(dict(subject=2,name='Beth',role='character',confirmed=True,sources=[dict(picture_id='face',attribute='identity')]))
        source=source.replace('The red mannequin named "A" stand in', 'The red mannequin named "A" and blue mannequin named "B" stand in').replace('not the red mannequin shapes.','not the red mannequin or blue mannequin shapes.')
        ref['guidance']['mappings'].append(dict(figure='the blue mannequin named "B"',subject=2))
        ref['guidance']['prompt_en']=source
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256']=hashlib.sha256(source.encode()).hexdigest()
        data=CompileInput.model_validate(raw);text=guide_text(data.pictures[-1],'picture',data)
        self.assertNotIn('mannequin',text.split('No mannequins')[0]);self.assertIn('the blue figure marks <Subject 2>',text)

    def test_existing_receipts_render_compact_without_mutating_sources_hashes_or_inputs(self):
        raw,ref,source=stage_input();before=copy.deepcopy(raw);data=CompileInput.model_validate(raw);key=input_hash(data)
        result=render(data,plan('{{guide:picture_3}} <Subject 1> stands up.'),'compact')
        detail=result.prompt.split('detailed_description:\n')[1].split('\n\noverall_soundscape:')[0]
        self.assertIn('From the first frame',detail);self.assertIn('the red figure marks <Subject 1>',detail)
        self.assertIn('<Subject 1> is shown full-body',detail);self.assertIn('Opening pose of <Subject 1>',detail)
        self.assertIn('preserve the blue cushion lettering "HOME"',detail)
        self.assertNotIn('Use this image as a composition guide',detail);self.assertNotIn('mannequin',result.prompt.split('No mannequins')[0])
        self.assertIn('viewpoint and spatial mapping only',result.prompt)
        self.assertLess(len(detail.split()),len(source.split())+30)
        self.assertEqual(raw,before);self.assertEqual(input_hash(data),key);self.assertEqual(data.pictures[-1].guidance.prompt_en,ref['guidance']['prompt_en'])
        self.assertEqual(render(data,result.interpretation,'compact').prompt,result.prompt)
        context=model_context(data);self.assertEqual(context['direction_guides'][0]['format'],'stage_compact_v2');self.assertNotIn('stage_imports',context)
        self.assertIn('From the first frame',context['direction_guides'][0]['verbatim_prompt_en'])

    def test_source_edits_or_absent_provenance_preserve_verbatim_behavior(self):
        raw,ref,source=stage_input();raw.pop('stage_imports')
        data=CompileInput.model_validate(raw);self.assertIsNone(compact_stage_guide(data,data.pictures[-1],'picture'))
        self.assertIn(ref['guidance']['prompt_en'],guide_text(data.pictures[-1],'picture',data))
        raw,ref,source=stage_input();ref['guidance']['prompt_en']=ref['guidance']['prompt_en'].replace('35mm','50mm')
        data=CompileInput.model_validate(raw);self.assertIsNone(compact_stage_guide(data,data.pictures[-1],'picture'))
        self.assertIn('50mm',guide_text(data.pictures[-1],'picture',data))

    def test_props_use_existing_background_by_id_without_an_object_subject_or_new_slot(self):
        raw,ref,_=stage_input();raw['pictures'].append(dict(id='room',slot=7,name='Room',role='environment',description_en='a room with a sofa',confirmed=True,linked_to_h3=True))
        ref['guidance']['scene_props']=[dict(name='sofa',shape='the white box',relation='existing',source_picture_id='room',locator_en='the sofa beneath the window')]
        data=CompileInput.model_validate(raw);text=guide_text(data.pictures[2],'picture',data)
        self.assertIn('existing sofa in <Picture 7> (the sofa beneath the window)',text)
        self.assertNotIn('additional',text);self.assertNotIn('1.8',text);self.assertIn('marks the existing sofa',text)
        self.assertEqual(len(data.active_units),1);self.assertEqual(len(data.pictures),4)
        raw['pictures'][-1]['slot']=4;data=CompileInput.model_validate(raw)
        self.assertIn('existing sofa in <Picture 4>',guide_text(data.pictures[2],'picture',data))
        raw['pictures'][-1]['excluded']=True
        with self.assertRaises(ValidationError):CompileInput.model_validate(raw)

    def test_additional_props_keep_explicit_sizes_and_custom_notes_remain_verbatim(self):
        raw,ref,_=stage_input();ref['guidance']['prompt_en']+='\nManual note: the sofa has two separate cushions.'
        data=CompileInput.model_validate(raw);text=guide_text(data.pictures[-1],'picture',data)
        self.assertIn('sofa additional to',text);self.assertIn('1.8 m long',text);self.assertIn('Manual note: the sofa has two separate cushions.',text)

    def test_no_static_camera_default_and_selected_direction_is_unchanged(self):
        for camera in [None,dict(movement='static'),dict(movement='push_in',speed='slow')]:
            raw,ref,_=stage_input()
            if camera:raw['camera']=camera
            data=CompileInput.model_validate(raw)
            narrative=('{{camera:main}} ' if camera else '')+'{{guide:picture_3}} <Subject 1> stands up.'
            detail=render(data,plan(narrative),'camera').prompt.split('detailed_description:\n')[1]
            self.assertEqual('static' in detail,bool(camera and camera['movement']=='static'))
            self.assertEqual('pushes in at slow speed' in detail,bool(camera and camera['movement']=='push_in'))
            self.assertEqual(data.camera.model_dump(exclude_none=True).get('movement') if data.camera else None,camera.get('movement') if camera else None)

    def test_video_keeps_all_timing_motion_late_presence_and_explicit_camera(self):
        raw,ref,_=stage_input('video');data=CompileInput.model_validate(raw);text=guide_text(data.videos[0],'video',data)
        for expected in ['outside the frame','From 0.5s to 3.0s','moves left and turns 70 degrees','From 3.0s to 4.5s','camera dollies in','From 4.5s to 5.0s','camera remains stationary']:
            self.assertIn(expected,text)
        self.assertIn('whenever visible',text);self.assertNotIn('already visible',text)

    def test_frame_anchors_remain_explicit_and_uncompacted(self):
        raw,ref,source=stage_input();ref['role']='frame_anchor';ref['guidance'].update(anchor='first',workflow='declared test workflow')
        data=CompileInput.model_validate(raw);text=guide_text(data.pictures[-1],'picture',data)
        self.assertTrue(text.startswith('The shot begins from <Picture 3>.'));self.assertIn(source,text)

    def test_old_default_prop_fields_are_omitted_from_historical_serialization(self):
        raw=catalogue_input();raw['pictures'].append(picture(mappings=[dict(figure='left figure',subject=1)]))
        data=CompileInput.model_validate(raw);self.assertNotIn('scene_props',data.pictures[-1].guidance.model_dump())


class StageValidatedWordingTests(unittest.TestCase):
    def fixture(self):
        raw, ref, source = stage_input()
        source = source.replace('seated upright, with both feet on the floor',
            'seated upright with its knees bent at a right angle, both feet on the floor and its arms lowered at its sides')
        ref['guidance']['prompt_en'] = source
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        raw['pictures'].append(dict(id='room', slot=4, role='environment', name='Room',
            description_en='a room with a sofa', confirmed=True, linked_to_h3=True))
        raw['active_units'].append(dict(subject=2, name='Room', role='environment', confirmed=True,
            sources=[dict(picture_id='room', attribute='environment')]))
        ref['guidance']['scene_props'] = [dict(name='sofa', shape='the white box', relation='existing',
            source_picture_id='room', locator_en='sofa')]
        return raw, ref

    def test_validated_paragraph_order_merges_equivalent_opening_without_losing_constraints(self):
        raw, ref = self.fixture(); data = CompileInput.model_validate(raw); before = data.model_dump()
        interpretation = plan('{{guide:picture_3}} <Subject 1> is sitting naturally on the sofa of <Subject 2> with her feet resting on the floor. <Subject 1> stands up after 2 seconds.')
        result = render(data, interpretation, 'validated')
        detail = result.prompt.split('detailed_description:\n')[1].split('\n\noverall_soundscape:')[0]
        self.assertEqual(detail.count('From the first frame,'), 1)
        self.assertIn('From the first frame, <Subject 1> already has its referenced appearance', detail)
        self.assertIn('existing sofa in <Subject 2>', detail)
        self.assertIn('<Subject 1> sits naturally upright', detail)
        for constraint in ['both feet on the floor', 'knees at 90 degrees', 'arms at its sides', '35mm', 'Horizontal'.lower(), 'after 2 seconds', 'HOME']:
            self.assertIn(constraint, detail)
        self.assertNotIn('is sitting naturally', detail)
        self.assertLess(detail.index('stands up after 2 seconds'), detail.index('No mannequins'))
        self.assertTrue(detail.endswith('No mannequins, white box, floor grid, or transition from the preview into the finished scene appears.'))
        self.assertGreaterEqual(detail.count('\n\n'), 4)
        self.assertEqual(data.model_dump(), before)
        self.assertEqual(render(data, result.interpretation, 'validated').prompt, result.prompt)

    def test_timed_or_different_openings_are_not_removed(self):
        for opening in [
            'After 2 seconds, <Subject 1> is sitting naturally on the sofa of <Subject 2> with her feet resting on the floor.',
            '<Subject 1> is sitting naturally on the sofa of <Subject 2> with her feet resting on a cushion.',
            '<Subject 1> is sitting naturally on the chair of <Subject 2> with her feet resting on the floor.',
            '<Subject 1> is sitting naturally on the sofa of <Subject 2> with her feet resting on the floor and arms crossed.',
        ]:
            raw, _ = self.fixture(); data = CompileInput.model_validate(raw)
            result = render(data, plan('{{guide:picture_3}} ' + opening), 'keep')
            self.assertIn(opening, result.prompt)

    def test_custom_source_pose_and_orientation_are_kept(self):
        raw, ref = self.fixture()
        ref['guidance']['prompt_en'] = ref['guidance']['prompt_en'].replace('at a right angle', 'at 70 degrees')
        ref['guidance']['prompt_en'] += '\nKeep the left hand raised and the right foot pointing outward.'
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(ref['guidance']['prompt_en'].encode()).hexdigest()
        text = compact_stage_guide(CompileInput.model_validate(raw), CompileInput.model_validate(raw).pictures[2], 'picture')
        self.assertIn('at 70 degrees', text)
        self.assertIn('Keep the left hand raised and the right foot pointing outward.', text)
        self.assertNotIn('knees at 90 degrees', text)

    def test_exclusions_close_their_own_shot_without_moving_camera_or_dialogue(self):
        from test_shots import preset
        raw, _ = self.fixture()
        raw.update(request='#full <Subject 1> waits. At 00:03.000, #close <Subject 1> speaks.',
                   shot_presets=[preset('full', 'full').model_dump(), preset('close', 'close').model_dump()],
                   dialogues=[dict(id='d1', text='  Exact words!  ', language='English', speaker_subject=1, confirmed=True)])
        data = CompileInput.model_validate(raw)
        interpretation = plan('{{shot:s1}} {{guide:picture_3}} <Subject 1> waits. {{shot:s2}} {{dialogue:d1}}')
        result = render(data, interpretation, 'shots').prompt
        detail = result.split('detailed_description:\n')[1].split('\n\noverall_soundscape:')[0]
        self.assertLess(detail.index('waits.'), detail.index('No mannequins'))
        self.assertLess(detail.index('No mannequins'), detail.index('[Shot 2]'))
        self.assertIn('appears.\n\n[Shot 2]', detail)
        self.assertEqual(detail.count('No mannequins'), 1)
        self.assertEqual(detail.count('<d>[English]   Exact words!  </d>'), 1)
        self.assertIn('At 00:03.000', detail)
        self.assertNotIn('{{', detail)

    def test_offscreen_mapping_and_closing_guide_do_not_force_opening_presence(self):
        raw, ref = self.fixture()
        source = ref['guidance']['prompt_en'] + '\n<Subject 1> is outside the frame until 2 seconds.'
        ref['guidance']['prompt_en'] = source
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        data = CompileInput.model_validate(raw); text = compact_stage_guide(data, data.pictures[2], 'picture')
        self.assertIn('whenever visible', text); self.assertNotIn('occupies', text)
        self.assertIn('outside the frame until 2 seconds', text)
        ref['role'] = 'composition_previz'
        ref['guidance']['prompt_en'] = source.replace('opening frame', 'closing frame')
        raw['stage_imports'][0]['references']['g']['source_prompt_sha256'] = hashlib.sha256(ref['guidance']['prompt_en'].encode()).hexdigest()
        data = CompileInput.model_validate(raw); text = compact_stage_guide(data, data.pictures[2], 'picture')
        self.assertTrue(text.startswith('At the closing frame'))
        self.assertNotIn('From the first frame', text)

    def test_appended_manual_visibility_note_does_not_force_opening_presence(self):
        raw, ref = self.fixture()
        # Keep the original receipt hash: this is a note appended after import.
        note = '<Subject 1> stays outside the frame until 2 seconds.'
        ref['guidance']['prompt_en'] += '\n' + note
        data = CompileInput.model_validate(raw)
        text = compact_stage_guide(data, data.pictures[2], 'picture')
        self.assertIn('whenever visible', text)
        self.assertNotIn('occupies', text)
        self.assertIn(note, text)
