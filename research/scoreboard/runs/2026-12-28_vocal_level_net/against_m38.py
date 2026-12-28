"""The earlier lab version (VoiceTimbreAudioAnalyzer, run 2026-12-22_voice_timbre) and this one on the check songs, by the official grade: with the 20 s rule, and as it was before the rule."""
from learn import *; import json; from research.scoreboard import scoreboard as B
IDS=[f'{i:02d}' for i in range(2,21,2)]; SIG=next(s for s in B.SPEC['signals'] if s['name']=='vocal_level')
def rec(t):
    from tools.choreography_probe import load_audio_mono; from research.benchmarks.run_benchmark import load_model_class; from research.scoreboard.record import record_track; f=next(x['file'] for x in B.TRACKS['tracks'] if x['id']==t)
    return t,record_track(load_audio_mono(str(REPO/B.TRACKS['audio_dir']/f)),load_model_class('VoiceTimbreAudioAnalyzer',str(REPO)))['vocal_level']
if __name__=='__main__':
    with ProcessPoolExecutor(5) as e: old=dict(e.map(rec,IDS))
    new={t:np.load(REPO/f'research/scoreboard/output/VocalLevelNetAudioAnalyzer/{t}.npz')['vocal_level'] for t in IDS}
    for rule in (20.,0.):
        B.VOICE_MIN_S=rule
        for name,E in (('earlier',old),('this run',new)):
            q=[]
            for t in IDS:
                T=json.loads((REPO/f'research/truth/tracks/{t}.json').read_text(encoding='utf-8')); z=dict(np.load(REPO/f'research/truth/tracks/{t}.curves.npz')); q.append(100*B.grade_signal(SIG,E[t],T,z,60.)['checked'])
            print(f'rule {rule:.0f} s',name,'%.1f |'%np.nanmean(q),' '.join('%.0f'%x for x in q))
