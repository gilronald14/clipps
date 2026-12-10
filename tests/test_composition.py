from pathlib import Path
import subprocess
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import composition
import speech_chunks
import workspace as w
from test_offline_scan import OfflineTests as _OfflineTests


class CompositionTests(unittest.TestCase):
    wait = _OfflineTests.wait

    def test_stable_camera_and_two_face_selection(self):
        one=[(.1,.25,.2,.3)]
        two=one+[(.7,.25,.2,.3)]
        self.assertEqual(composition.decide([(0,one),(1,two),(2,two)],'interview',640,360)['fit'],'stack')
        self.assertEqual(composition.decide([(5,one),(6,one)],'gameplay',640,360)['fit'],'webcam')
        self.assertEqual(composition.decide([(5,one)],'tutorial',640,360),{})
        self.assertEqual(composition.decide([(5,[])],'interview',640,360),{})

    def test_overlap_owns_word_once(self):
        chunks=list(speech_chunks.windows([b'12345678',b'abcdefgh'],rate=2,context_seconds=1))
        self.assertEqual(chunks,[(b'12345678abcd',0,0,2),(b'5678abcdefgh',1,2,4)])
        for n,(offset,left,right) in enumerate([(0,0,2),(1,2,4)]):
            word=SimpleNamespace(word='hello',start=1.9-offset,end=2.1-offset)
            cue=speech_chunks.owned_segment(SimpleNamespace(words=[word]),offset,left,right,4)
            self.assertEqual(cue is not None, n==1)

    def test_taller_portrait_requires_consistent_distant_subject_and_side_room(self):
        samples = [(i / 5, [(.37, .25, .115, .20)]) for i in range(10)]
        shot = composition.direct_shot(samples, 640, 360)
        self.assertGreater(shot['focus_fraction'], .6)
        self.assertLessEqual(shot['focus_fraction'] * 1920 / 360, 3.7)
        self.assertEqual(len(shot['camera']), 1)
        samples[-1] = (1.8, [(.58, .25, .115, .20)])
        self.assertLessEqual(composition.direct_shot(samples, 640, 360).get('focus_fraction', 0), .6)

    def test_shot_direction_separates_subjects_and_preserves_unknown_insert(self):
        left = [(.17,.24,.17,.28)]
        right = [(.64,.25,.18,.28)]
        samples = [(0,left),(.2,left),(.4,left),(1,right),(1.2,right),(1.4,right),
                   (2,[]),(2.2,[]),(2.4,[])]
        shots = composition.direct_shots(samples, [1,2], 0,3, 854,480)
        self.assertEqual([shot['fit'] for shot in shots], ['follow','follow','blur'])
        self.assertLess(shots[0]['camera'][0][1], shots[1]['camera'][0][1])
        self.assertEqual(shots[0]['focus_fraction'], .8)
        self.assertEqual(composition.direct_shots(samples, [1], 0,2, 640,320)[0]['fit'], 'blur')
        parts = list(composition.render_parts([{'start':.2,'end':2.5}], {'fit':'blur','shots':shots}))
        self.assertEqual([(p['start'],p['end']) for p,_ in parts], [(.2,1),(1,2),(2,2.5)])
        self.assertEqual([clip['fit'] for _,clip in parts], ['follow','follow','blur'])
        composition.validate({'shots': shots})

    def test_constrained_portrait_graph_and_source_cut_decode(self):
        with tempfile.TemporaryDirectory() as root:
            source = Path(root)/'cut.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                            'color=black:size=854x480:duration=1.5:rate=30','-f','lavfi','-i',
                            'color=white:size=854x480:duration=1.5:rate=30',
                            '-filter_complex','[0:v][1:v]concat=n=2:v=1:a=0',
                            '-threads','1',str(source)],check=True)
            cuts = composition.find_cuts(str(source), .4, 2.8)
            self.assertEqual(len(cuts), 1)
            self.assertAlmostEqual(cuts[0], 1.5, delta=.05)
            destination = Path(root)/'portrait.mp4'
            clip = dict(fit='follow',camera=[[0,.25,.5]],focus_fraction=.667,x=.5,y=.5)
            subprocess.run(['ffmpeg','-v','error','-i',str(source),'-vf',
                            composition.graph(clip,0,720,1280),'-threads','1',
                            str(destination)],check=True)
            self.assertEqual((w.probe(destination)['width'],w.probe(destination)['height']), (720,1280))

    def test_project_layouts_real_decode(self):
        with tempfile.TemporaryDirectory() as root,patch.object(w,'DATA',Path(root)):
            source=Path(root)/'two-panels.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                'testsrc2=size=320x180:duration=1:rate=12','-threads','1',str(source)],check=True)
            p=w.create(source)
            p['clips']=[]
            for mode in ['stack','webcam','follow']:
                c=w.new_clip(0,1,mode)
                c.update(fit=mode,camera=[[0,.3,.5],[.5,.6,.5]],crf=25)
                p['clips'].append(c)
            planned = w.new_clip(0,1,'Shot-aware')
            planned['shots'] = [
                dict(start=0,end=.5,fit='follow',camera=[[0,.4,.5]],focus_fraction=.667),
                dict(start=.5,end=1,fit='blur'),
            ]
            p['clips'].append(planned)
            p=w.save(p['id'],p)
            result=self.wait(p,w.start(p['id'],'export',[c['id'] for c in p['clips']]))
            self.assertEqual(len(result['jobs'][-1]['files']),4)
            for file in result['jobs'][-1]['files']:
                self.assertEqual(w.probe(file)['height'],1280)
                self.assertAlmostEqual(w.probe(file)['duration'],1,delta=.13)
del _OfflineTests
