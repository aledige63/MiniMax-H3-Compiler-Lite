import copy
import json
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.compiler import StructuralError, render
from app.domain import CompileInput, Interpretation
from app.interpreter import OllamaClient, model_context
from app.narrative import NarrativePlan, response_schema
from test_inline_direction import block, plan
from test_m0 import data
from test_shots import preset


class CameraNotesTests(unittest.TestCase):
    def setUp(self):
        self.raw = data().model_dump()
        self.raw.update(dialogues=[], request=(
            '[[regia:c1]] <Subject 1> seduta sul divano di <Subject 2>. dopo due secondi '
            '[[regia:c2]] <Subject 1> che si alza in piedi. si aggiusta i capelli con entrambe le mani e porta le mani sul seno.'),
            camera_blocks=[block('c1', framing='medium_close', angle='eye_level', movement='static', subject=1),
                block('c2', framing='medium_close', angle='eye_level', movement='pedestal_up', speed='slow',
                      subject=1, notes='fino a quando Subject 1 si ferma')])
        self.parts = [dict(segment_id='r1'), dict(action_en='<Subject 1> is sitting on the sofa of <Subject 2>.'),
            dict(segment_id='r2'), dict(action_en='<Subject 1> stands up, adjusts her hair with both hands and places her hands on her chest.')]
        self.translation = 'Continue the camera movement until <Subject 1> stops.'

    def proposal(self, notes):
        return plan(self.parts).model_copy(update={'camera_notes_en': notes})

    def test_Alex_note_and_two_seconds_are_inserted_at_the_pedestal_without_rewriting_action(self):
        inputs = CompileInput.model_validate(self.raw)
        interpretation = self.proposal({'c2': self.translation}).interpretation()
        text = render(inputs, interpretation, 'Alex').prompt.split('detailed_description:\n')[1]
        self.assertEqual(text.count(self.translation), 1)
        self.assertEqual(text.count('After 2 seconds,'), 1)
        self.assertLess(text.index('After 2 seconds,'), text.index('moves upward in a pedestal move at slow speed.'))
        self.assertLess(text.index('moves upward'), text.index(self.translation))
        self.assertLess(text.index(self.translation), text.index('<Subject 1> stands up'))
        self.assertIn(self.parts[-1]['action_en'], text)
        self.assertEqual(text.count('[Shot '), 1)
        self.assertEqual(interpretation.camera_notes_en, {'c2': self.translation})
        self.assertEqual(self.raw['camera_blocks'][1]['camera']['notes'], 'fino a quando Subject 1 si ferma')

    def test_missing_empty_or_extra_translations_are_reported_including_historical_plan_replay(self):
        for translations in [None, {}, {'c2': ''}, {'c2': '  '}, {'c2': '...'}]:
            with self.subTest(translations=translations), self.assertRaisesRegex(StructuralError, 'omesso.*c2'):
                render(CompileInput.model_validate(self.raw), self.proposal(translations).interpretation(), 'missing')
        with self.assertRaisesRegex(StructuralError, 'non richieste'):
            render(CompileInput.model_validate(self.raw), self.proposal({'c2': self.translation, 'c9': 'Extra.'}).interpretation(), 'extra')
        old = Interpretation(narrative_en='<Subject 1> waits.', estimated_duration_s=8.0, question=None)
        self.assertNotIn('camera_notes_en', old.model_dump())
        with self.assertRaisesRegex(StructuralError, 'omesso.*c2'):
            render(CompileInput.model_validate(self.raw), old, 'historical-recompile')

    def test_notes_cannot_inject_events_sections_unknown_or_broken_references(self):
        for translation in ['{{camera:main}}', '[Shot 2] Stop.', 'summary: Extra.',
                'Stop.\nExtra.', '<Subject 99> stops.', '<d>Stop</d>.', 'Stop at <Subject 1.', 'Stop > now.']:
            with self.subTest(translation=translation), self.assertRaisesRegex(StructuralError, 'note di regia tradotte'):
                render(CompileInput.model_validate(self.raw), self.proposal({'c2': translation}).interpretation(), 'invalid')

    def test_one_call_translates_notes_and_omission_produces_specific_error_without_retry(self):
        inputs = CompileInput.model_validate(self.raw)
        context = model_context(inputs)
        self.assertEqual(context['camera_notes_to_translate']['c2']['text'], 'fino a quando Subject 1 si ferma')
        self.assertNotIn('camera', context['request_segments'][1]['events'][0])
        event = context['request_segments'][1]['events'][0]
        self.assertNotIn('timing_en', event)
        self.assertEqual(event['delay_s'], 2.0)  # Disponibile per la stima, non come prosa da tradurre.
        schema = response_schema(inputs)['anyOf'][0]['properties']['camera_notes_en']
        self.assertEqual(schema['required'], ['c2'])
        self.assertFalse(schema['additionalProperties'])
        for notes, status in [({'c2': self.translation}, 'proposal'), (None, 'error')]:
            wire = self.proposal(notes).model_dump()
            with patch.object(OllamaClient, '_request', side_effect=[
                    dict(models=[dict(name='synthetic', digest='test')]),
                    dict(done=True, done_reason='stop', message=dict(content=json.dumps(wire)))]) as request:
                result = OllamaClient().compile(inputs, 'synthetic')
            self.assertEqual(result.status, status)
            self.assertEqual(result.metrics.inference_calls, 1)
            self.assertEqual(request.call_count, 2)  # Inventario e singola inferenza.
            if status == 'error':
                self.assertIn('omesso', result.issues[0])
                self.assertIn('c2', result.issues[0])

    def test_notes_only_and_adjacent_blocks_need_no_invented_action_prose(self):
        raw = self.raw | dict(request='[[regia:c1]] [[regia:c2]]', camera_blocks=[
            block('c1', notes='Composizione simmetrica.'), block('c2', notes='Non muovere la camera.')])
        p = plan([dict(segment_id='r1')]).model_copy(update={'camera_notes_en':
            {'c1': 'Use a symmetrical composition.', 'c2': 'Do not move the camera.'}}).interpretation()
        result = render(CompileInput.model_validate(raw), p, 'notes-only')
        self.assertIn('[Shot 1] From the first frame, use a symmetrical composition. Do not move the camera.', result.prompt)
        for invented in ['An actor enters.', self.translation]:
            bad = p.model_copy(update={'narrative_en': '{{segment:r1}} ' + invented})
            with self.assertRaisesRegex(StructuralError, 'tratto vuoto'):
                render(CompileInput.model_validate(raw), bad, 'invented')

    def test_general_camera_notes_follow_the_event_including_before_and_after_dialogue(self):
        raw = data().model_dump()
        raw['camera'] = dict(movement='pedestal_up', notes='Sale fino al soffitto.', dialogue_id='d1')
        for placement, narrative in [('during_dialogue', '{{camera:main}} {{dialogue:d1}}'),
                                      ('after_dialogue', '{{dialogue:d1}} {{camera:main}}')]:
            raw['camera']['placement'] = placement
            p = self.proposal(None).interpretation().model_copy(update={'narrative_en': narrative,
                'camera_notes_en': {'main': 'Raise the camera up to the ceiling.'}})
            inputs = CompileInput.model_validate(raw)
            self.assertNotIn('notes', model_context(inputs)['camera_direction'])
            text = render(inputs, p, placement).prompt.split('detailed_description:\n')[1]
            self.assertEqual(text.count('Raise the camera up to the ceiling.'), 1)
            self.assertIn('The camera moves upward in a pedestal move. Raise the camera up to the ceiling.', text)
            if placement == 'after_dialogue':
                self.assertLess(text.index('</d>.'), text.index('Raise the camera'))
            else:
                self.assertLess(text.index('Raise the camera'), text.index('<d>'))

    def test_reused_preset_notes_are_inserted_for_each_shot_and_unused_presets_need_no_translation(self):
        saved = preset('wide', 'wide').model_dump()
        saved['camera']['notes'] = 'Composizione simmetrica.'
        unused = copy.deepcopy(saved) | dict(tag='unused')
        raw = self.raw | dict(camera_blocks=[], request='#wide <Subject 1> attende. A 4 secondi #wide <Subject 1> si alza.', shot_presets=[saved, unused])
        p = self.proposal({'s1': 'Use a symmetrical composition.', 's2': 'Keep the composition symmetrical.'}).interpretation()
        p = p.model_copy(update={'narrative_en': '{{shot:s1}} <Subject 1> waits. {{shot:s2}} <Subject 1> stands up.'})
        inputs = CompileInput.model_validate(raw)
        self.assertEqual(set(model_context(inputs)['camera_notes_to_translate']), {'s1', 's2'})
        text = render(inputs, p, 'presets').prompt
        self.assertEqual(text.count('Use a symmetrical composition.'), 1)
        self.assertEqual(text.count('Keep the composition symmetrical.'), 1)
        self.assertIn('[Shot 2] At 00:04.000,', text)

    def test_question_has_no_partial_note_translation(self):
        for cls, values in [(NarrativePlan, dict(narrative_parts=None, summary_en=None)),
                            (Interpretation, dict(narrative_en=None))]:
            with self.assertRaises(ValidationError):
                cls(**values, estimated_duration_s=None, question='Quando fermare la camera?', camera_notes_en={'c2': 'Stop.'})


if __name__ == '__main__':
    unittest.main()
