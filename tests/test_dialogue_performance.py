import json
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api import create_app
from app.compiler import StructuralError, render
from app.domain import CompileInput, Interpretation
from app.interpreter import OllamaClient, model_context
from app.narrative import NarrativePlan, response_schema
from test_api import FakeOllama
from test_m0 import data


def proposal(parts):
    return NarrativePlan(narrative_parts=parts, summary_en='<Subject 1> speaks and lowers her hands.',
        estimated_duration_s=8.0, question=None)


class DialoguePerformanceTests(unittest.TestCase):
    def setUp(self):
        self.raw = data().model_dump()
        self.raw['request'] = ('<Subject 1> appoggia il palmo sinistro sul polso destro e dice '
            'con atteggiamento calmo e rassicurante battuta d1. Poi abbassa le mani.')
        self.raw['dialogues'][0]['text'] = '  Sono qui.  '
        self.parts = [dict(action_en='<Subject 1> rests her left palm on her right wrist.'),
            dict(dialogue_id='d1', performance_en='with a calm and reassuring manner'),
            dict(action_en='Then, <Subject 1> lowers her hands.')]

    def test_direction_survives_event_assembly_at_the_line_without_changing_words_or_actions(self):
        plan = proposal(self.parts).interpretation()
        self.assertEqual(plan.dialogue_performances_en, {'d1': 'with a calm and reassuring manner'})
        result = render(CompileInput.model_validate(self.raw), plan, 'performance')
        text = result.prompt.split('detailed_description:\n')[1].split('\n\noverall_soundscape:')[0]
        self.assertIn('right wrist. <Subject 1> (S1) says, with a calm and reassuring manner: '
            '<d>[Italian]   Sono qui.  </d>. Then, <Subject 1> lowers her hands.', text)
        self.assertEqual(text.count('with a calm and reassuring manner'), 1)
        self.assertEqual(text.count('</d>.'), 1)
        self.assertEqual(self.raw['dialogues'][0]['text'], '  Sono qui.  ')

    def test_directions_stay_with_their_line_when_speech_order_differs_from_list_order(self):
        self.raw['dialogues'].append(dict(self.raw['dialogues'][0], id='d2', speaker_subject=2, text='Aspetta.'))
        plan = proposal([dict(dialogue_id='d2', performance_en='firmly'),
            dict(dialogue_id='d1', performance_en='gently')]).interpretation()
        text = render(CompileInput.model_validate(self.raw), plan, 'two-lines').prompt
        self.assertIn('<Subject 2> (S1) says, firmly: <d>[Italian] Aspetta.</d>.', text)
        self.assertIn('<Subject 1> (S2) says, gently: <d>[Italian]   Sono qui.  </d>.', text)
        self.assertLess(text.index('says, firmly'), text.index('says, gently'))

    def test_configured_voice_is_preserved_with_complementary_request_direction(self):
        self.raw['dialogues'][0].update(voice_mode='whispering', voice_tone='con voce roca')
        inputs = CompileInput.model_validate(self.raw)
        plan = proposal(self.parts).interpretation().model_copy(update={'voice_tones_en': {'d1': 'in a hoarse voice'}})
        text = render(inputs, plan, 'complementary').prompt
        self.assertIn('says, whispering, in a hoarse voice, with a calm and reassuring manner:', text)
        self.assertEqual(model_context(inputs)['voice_tones_to_translate'], {'d1': 'con voce roca'})

    def test_audio_reference_can_receive_direction_but_copy_cannot_change_recording(self):
        raw = self.raw | dict(dialogues=[], audio_references=[dict(id='a8', slot=2, media_id='fixture',
            role='speech', mode='reference', measured_duration_s=2.0, sample_rate=8000, sample_count=16000,
            channels=1, speaker_subject=2, transcript='  Eccomi.  ', confirmed=True, linked_to_h3=True)])
        parts = [dict(off_screen_audio_id='a8', listener_subject=1, performance_en='firmly')]
        plan = proposal(parts).interpretation()
        text = render(CompileInput.model_validate(raw), plan, 'reference').prompt
        self.assertIn('says in an off-screen voiceover, firmly: <d>[Italian]   Eccomi.  </d>.', text)
        self.assertEqual(text.count('listens with lips completely closed'), 1)
        raw['audio_references'][0]['mode'] = 'copy'
        with self.assertRaisesRegex(StructuralError, 'modalità Copia'):
            render(CompileInput.model_validate(raw), plan, 'copy-direction')
        parts[0]['performance_en'] = None
        text = render(CompileInput.model_validate(raw), proposal(parts).interpretation(), 'copy').prompt
        self.assertIn('preserving its original voice, words, timing and delivery', text)
        self.assertNotIn('firmly', text)

    def test_invalid_directions_and_unknown_line_ids_are_rejected(self):
        inputs = CompileInput.model_validate(self.raw)
        for phrase in ['', '  ', '<d>Words</d>', '{{dialogue:d1}}', 'summary: extra',
                       '[Shot 2]', 'calmly\nThen', 'calmly.', 'x' * 501]:
            parts = [dict(dialogue_id='d1', performance_en=phrase)]
            with self.subTest(phrase=phrase), self.assertRaisesRegex(StructuralError, 'indicazione interpretativa'):
                render(inputs, proposal(parts).interpretation(), 'invalid')
        plan = proposal(self.parts).interpretation().model_copy(update={'dialogue_performances_en': {'d9': 'firmly'}})
        with self.assertRaisesRegex(StructuralError, 'battute non disponibili'):
            render(inputs, plan, 'unknown')

    def test_no_direction_keeps_old_output_and_new_decoder_requires_explicit_null_or_phrase(self):
        old = Interpretation(narrative_en='{{dialogue:d1}}', estimated_duration_s=8.0, question=None)
        self.assertNotIn('dialogue_performances_en', old.model_dump())
        new = proposal([dict(dialogue_id='d1', performance_en=None)]).interpretation()
        self.assertNotIn('dialogue_performances_en', new.model_dump())
        inputs = CompileInput.model_validate(self.raw | dict(request='<Subject 1> dice battuta d1.'))
        self.assertEqual(render(inputs, old, 'old').prompt.split('detailed_description:')[1],
                         render(inputs, new, 'new').prompt.split('detailed_description:')[1])
        event = response_schema(inputs)['$defs']['DialoguePart']
        self.assertIn('performance_en', event['required'])
        self.assertIn({'type': 'null'}, event['properties']['performance_en']['anyOf'])

    def test_single_inference_preserves_direction_and_reports_invalid_metadata_without_retry(self):
        inputs = CompileInput.model_validate(self.raw)
        for phrase, status in [('with a calm and reassuring manner', 'proposal'), ('{{dialogue:d1}}', 'error')]:
            parts = [dict(self.parts[0]), dict(dialogue_id='d1', performance_en=phrase), dict(self.parts[2])]
            reply = dict(done=True, done_reason='stop', message=dict(content=proposal(parts).model_dump_json()))
            with patch.object(OllamaClient, '_request', side_effect=[
                    dict(models=[dict(name='test', digest='fixture')]), reply]) as request:
                result = OllamaClient().compile(inputs, 'test')
            self.assertEqual(result.status, status)
            self.assertEqual(result.metrics.inference_calls, 1)
            self.assertEqual(request.call_count, 2)
            self.assertNotIn('  Sono qui.  ', json.dumps(request.call_args.args[1]))
            if status == 'error':
                self.assertIn('indicazione interpretativa', result.issues[0])

    def test_saved_job_metadata_and_version_survive_later_draft_edits(self):
        fake = FakeOllama()
        fake.plan = proposal([dict(dialogue_id='d1', performance_en='reassuringly')]).interpretation().model_copy(
            update={'summary_en': 'An unseen narrator delivers a reassuring line.'})
        with tempfile.TemporaryDirectory() as directory, TestClient(create_app(directory, fake), base_url='http://127.0.0.1:8767') as client:
            cut = client.get('/api/workspace').json()['id']
            def command(**extra):
                return dict(command_id=str(uuid4()), expected_revision=client.get(f'/api/cuts/{cut}').json()['revision'], **extra)
            self.assertEqual(client.post(f'/api/cuts/{cut}/items', json=command(kind='dialogue')).status_code, 200)
            raw = dict(request='Voce narrante rassicurante, battuta d1.', pictures=[], dialogues=[dict(
                id='d1', text='  Sono qui.  ', language='Italian', delivery='narrator', speaker_subject=None, confirmed=True)])
            response = client.post(f'/api/cuts/{cut}/compile', json=command(cut_id=cut, input=raw, model='local-test'))
            self.assertEqual(response.status_code, 202, response.text)
            # Il TestClient possiede lo stesso worker dell'app, senza server esterno.
            client.app.state.worker.pending.join()
            job = client.get('/api/jobs/' + response.json()['id']).json()
            self.assertEqual(job['result']['interpretation']['dialogue_performances_en'], {'d1': 'reassuringly'})
            before = client.get(f'/api/cuts/{cut}').json()['versions'][-1]
            raw['request'] = 'Voce narrante, battuta d1.'
            self.assertEqual(client.put(f'/api/cuts/{cut}/draft', json=command(input=raw)).status_code, 200)
            self.assertEqual(client.get(f'/api/cuts/{cut}').json()['versions'][-1], before)
            self.assertIn('says in an off-screen voiceover, reassuringly:', before['text'])
            self.assertEqual(fake.calls, 1)

    def test_clarification_cannot_contain_partial_performance(self):
        with self.assertRaises(ValidationError):
            Interpretation(narrative_en=None, estimated_duration_s=None, question='Quale tono?',
                dialogue_performances_en={'d1': 'firmly'})


if __name__ == '__main__':
    unittest.main()
