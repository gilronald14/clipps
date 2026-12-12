import json
import unittest

import editorial_director as director
import editorial


class DirectorTests(unittest.TestCase):
    def setUp(self):
        self.source = {'width': 640, 'height': 360, 'audio': True}
        self.options = {'count': 1, 'profile': 'podcast'}
        self.clip = dict(start=0, end=30, evidence={
            'opening': [dict(cue=0, text='The bus runs later.', start=0, end=2)],
            'context': [dict(cue=1, text='The route serves the hospital.', start=2, end=15)],
            'closing': [dict(cue=2, text='The night shift can ride home.', start=15, end=30)]},
            render={'fit':'blur'}, enhancements={'music':None,'graphics':None,'b_roll':None})
        self.plan = editorial.seal({'clips':[self.clip], 'transcript':[{}, {}, {}]})
        self.choice = dict(candidate=0, hook=0, context=[1], payoff=2,
                           background='neutral', captions='plain', graphics='off', music='off', b_roll='off')

    def test_compact_contract_keeps_full_story_and_rejects_unoffered_edit(self):
        evidence = director.request_evidence(self.plan, self.source, self.options)
        candidate = director.compact_candidate(self.plan, evidence)
        self.assertEqual(len(candidate['spoken_cues']), 3)
        self.assertNotIn('word_edges', json.dumps(candidate))
        response = dict(candidate=0, story='accept', treatment='neutral', earlier_context=None, later_ending=None)
        decision, = director.compact_decisions(json.dumps(response), candidate, evidence)
        self.assertEqual(decision['background'], 'neutral')
        with self.assertRaises(director.DecisionError) as failure:
            director.compact_decisions(json.dumps(dict(response, later_ending=42)), candidate, evidence)
        self.assertEqual(failure.exception.details, dict(code='unoffered_value', field='later_ending', identifier=42))
        self.assertEqual(director.compact_decisions(
            json.dumps(dict(response, story='abstain', treatment='keep')), candidate, evidence), [])

    def fake(self, raw):
        class Fake:
            name = 'fixture'
            def decide(self, evidence):
                return raw
        return Fake()

    def test_validate_before_applying_allowlisted_changes(self):
        result = director.direct(self.plan, self.source, self.options,
                                 self.fake(json.dumps(dict(version=1, selections=[self.choice]))))
        self.assertEqual(result['director']['status'], 'advisory')
        self.assertEqual(result['clips'][0]['render']['fit'], 'fit')
        self.assertEqual(result['clips'][0]['end'], 30)
        self.assertEqual(self.clip['render']['fit'], 'blur')

    def test_invalid_output_keeps_heuristic_plan(self):
        for bad in (dict(hook=True), dict(payoff=9), dict(path='other.mp4'),
                    dict(music='download'), dict(context=[1,1]), dict(start=4)):
            result = director.direct(self.plan, self.source, self.options,
                                     self.fake(json.dumps(dict(version=1, selections=[dict(self.choice, **bad)]))))
            self.assertEqual(result['director']['status'], 'fallback')
            self.assertEqual(result['clips'], self.plan['clips'])

    def test_abstention_is_not_padded(self):
        result = director.direct(self.plan, self.source, self.options,
                                 self.fake('{"version":1,"selections":[]}'))
        self.assertEqual(result['clips'], [])
        self.assertEqual(result['director']['status'], 'abstained')

    def test_boundaries_must_reference_offered_whole_cues(self):
        clip = dict(self.clip, end=30, reasons=[])
        transcript = [{}, {}, {}, dict(start=30.2, end=33, text='They saved half an hour on the commute.')]
        plan = editorial.seal(dict(clips=[clip], transcript=transcript))
        source = dict(self.source, duration=40)
        options = dict(self.options, max_sec=34)
        choice = dict(self.choice, later_ending=3)
        reply = lambda value: self.fake(json.dumps(dict(version=1, selections=[value])))
        result = director.direct(plan, source, options, reply(choice))
        self.assertEqual(result['clips'][0]['end'], 33)
        self.assertEqual(result['clips'][0]['evidence']['closing'][0]['cue'], 3)
        result = director.direct(plan, source, options, reply(dict(choice, later_ending=2)))
        self.assertEqual(result['director']['status'], 'fallback')
        self.assertEqual(result['clips'][0]['end'], 30)
