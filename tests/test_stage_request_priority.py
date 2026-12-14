"""A Stage starting request is editable; its receipt is not a competing script."""
import copy
import unittest
from app.compiler import render
from app.direction import guide_opening_constraints
from app.domain import CompileInput
from app.interpreter import input_hash, model_context
from app.stage_guides import compact_stage_guide, request_overrides_stage
from app.store import digest
from test_stage_motion_natural import single_actor
from test_m5 import plan


class StageRequestPriorityTests(unittest.TestCase):
    def case(self):
        raw, ref, _ = single_actor()
        base = 'At the opening, <Subject 1> sits on the sofa. From 2.0s to 3.0s, <Subject 1> stands up.'
        raw['request'] = base
        raw['stage_imports'][0].update(origin=['scene-a', 'main'], request_base=dict(
            source_text=base, edited_text=base, inserted_text=base,
            request_before_sha256=digest(''), request_after_sha256=digest(base)))
        return raw, ref

    def test_unchanged_import_preserves_guide_and_whitespace_is_not_a_manual_override(self):
        for whitespace in [False, True]:
            raw, _ = self.case()
            if whitespace: raw['request'] = raw['request'].replace(' ', '  ') + '\n'
            data = CompileInput.model_validate(raw)
            self.assertFalse(request_overrides_stage(data, data.videos[0]))
            self.assertIn('From 2.0s to 3.0s', compact_stage_guide(data, data.videos[0], 'video'))
            self.assertTrue(guide_opening_constraints(data, data.videos[0]))

    def test_replacement_request_is_the_only_action_timeline_in_every_layer(self):
        raw, ref = self.case()
        raw['request'] = ('<Subject 1> è in piedi di fronte al divano, rilassata. Dopo circa 1,5 secondi '
                          'si volta alla propria destra e cammina disinvolta. Dopo circa 4 secondi esce dall’inquadratura.')
        ref['guidance']['prompt_en'] += '\nPreserve the blue cushion lettering "HOME".'
        data = CompileInput.model_validate(raw); before = copy.deepcopy(data.model_dump()); key = input_hash(data)
        context = model_context(data); guide = context['direction_guides'][0]
        self.assertEqual(guide['request_priority'], 'current_request')
        self.assertNotIn('opening_en', guide); self.assertNotIn('opening_authority', guide)
        self.assertEqual(guide_opening_constraints(data, data.videos[0]), {})
        text = guide['verbatim_prompt_en']
        for old in ['From 2.0s to 3.0s', 'starts seated', 'Opening:', 'Final composition:']:
            self.assertNotIn(old, text)
        for kept in ['<Subject 1>', '<Video 1>', '<Picture 4>', 'natural human performance', 'HOME', 'No proxy figures']:
            self.assertIn(kept, text)
        narrative = ('{{guide:video_1}} The scene opens with <Subject 1> standing relaxed in front of the sofa. '
                     'After approximately 1.5 seconds, <Subject 1> turns to her own right and walks casually. '
                     'At approximately 4 seconds, <Subject 1> exits the frame.')
        result = render(data, plan(narrative), key)
        detail = result.prompt.split('detailed_description:\n')[1].split('overall_soundscape:')[0]
        for action in ['standing relaxed', '1.5 seconds', 'walks casually', '4 seconds']:
            self.assertIn(action, detail)
        self.assertNotIn('From 2.0s to 3.0s', result.prompt)
        self.assertNotIn('Guide placement, orientation, path and timing', result.prompt)
        self.assertIn('weak_reference - compatible camera', result.prompt)
        self.assertEqual(data.model_dump(), before); self.assertEqual(input_hash(data), key)

    def test_added_user_instructions_and_edits_in_preview_also_have_priority(self):
        for change in ['append', 'preview', 'before_import']:
            raw, _ = self.case(); base = raw['stage_imports'][0]['request_base']
            raw['request'] += '\nInstead, wait until 4 seconds.'
            if change == 'preview':
                base.update(inserted_text=raw['request'], edited_text=raw['request'], request_after_sha256=digest(raw['request']))
            if change == 'before_import':
                base['request_before_sha256'] = digest('Instead, wait until 4 seconds.')
                base['request_after_sha256'] = digest(raw['request'])
            data = CompileInput.model_validate(raw)
            self.assertTrue(request_overrides_stage(data, data.videos[0]), change)

    def test_legacy_import_without_a_baseline_treats_current_prose_as_user_text(self):
        raw, _ = self.case(); raw['stage_imports'][0].pop('request_base')
        data = CompileInput.model_validate(raw)
        self.assertTrue(request_overrides_stage(data, data.videos[0]))

    def test_reimport_reuses_baseline_only_for_the_same_stage_origin(self):
        raw, _ = self.case(); receipt = raw['stage_imports'][0]
        new = copy.deepcopy(receipt); new.pop('request_base'); raw['stage_imports'].append(new)
        data = CompileInput.model_validate(raw)
        self.assertFalse(request_overrides_stage(data, data.videos[0]))
        new['origin'] = ['different-scene', 'main']
        data = CompileInput.model_validate(raw)
        self.assertTrue(request_overrides_stage(data, data.videos[0]))

    def test_regia_and_current_actions_remain_at_their_source_positions(self):
        raw, ref = self.case(); ref['role'] = 'subject_motion'
        raw['request'] = '[[regia:c1]] <Subject 1> è in piedi. Dopo due secondi [[regia:c2]] <Subject 1> cammina.'
        raw['camera_blocks'] = [dict(id='c1', camera=dict(framing='medium', movement='static')),
                                dict(id='c2', camera=dict(movement='pedestal_up', notes='Fino a quando si ferma.'))]
        data = CompileInput.model_validate(raw)
        interpretation = plan('{{segment:r1}} {{guide:video_1}} <Subject 1> stands. {{segment:r2}} <Subject 1> walks.').model_copy(
            update={'camera_notes_en': {'c2': 'Until the Subject stops.'}})
        detail = render(data, interpretation, input_hash(data)).prompt.split('detailed_description:\n')[1]
        for kept in ['static medium shot', 'After 2 seconds', 'pedestal move', 'Until the Subject stops.']:
            self.assertIn(kept, detail)
        self.assertLess(detail.index('<Subject 1> stands.'), detail.index('After 2 seconds'))
        self.assertLess(detail.index('pedestal move'), detail.index('<Subject 1> walks.'))
        self.assertNotIn('35mm', detail)

    def test_no_prose_or_no_stage_provenance_does_not_invent_an_override(self):
        raw, _ = self.case(); raw['request'] = '<Subject 1>'
        data = CompileInput.model_validate(raw)
        self.assertFalse(request_overrides_stage(data, data.videos[0]))
        raw, _ = self.case(); raw['stage_imports'] = []
        data = CompileInput.model_validate(raw)
        self.assertFalse(request_overrides_stage(data, data.videos[0]))


if __name__ == '__main__': unittest.main()
