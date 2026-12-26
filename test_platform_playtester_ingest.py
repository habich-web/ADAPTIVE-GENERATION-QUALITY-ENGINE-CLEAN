"""Synthetic fixtures exercising the browser archive integrity contract."""
import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from platform_playtester_ingest import load_bundle, FIELDS

REV='a'*40
CASE='forest-42-skybound'
def fixture(hero='skybound',theme='forest',seed=42,completed=True):
    return {'kind':'bounded-input-only-stage-attempt','full_stage_verified':completed,
            'full_campaign_verified':False,
            'identity':{'heroClass':hero,'theme':theme,'seed':seed},
            'result':{'policy':'route-sentinel-v3','status':'COMPLETED' if completed else 'STUCK',
                      'completed':completed,'steps':1000,'checkpoint':2,'deaths':1,
                      'furthestX':600,'bossHealth':0 if completed else 2},
            'snapshot':{'schema':1,'kind':'stage-attempts','producer_authenticated':False,
                        'overflow':False,'active':None,'attempts':[{
                            'attempt_id':'attempt-1','completed':int(completed),'jumps':12,
                            'landings':10,'falls':1,'collisions':2,'frames':1000,
                            'reason':'portal' if completed else 'stopped',
                            'context':{'hero':hero,'theme':theme,'rootTheme':theme,'seed':seed,'rootSeed':seed,
                                       'stage':0,'mode':'campaign','profile':'precision',
                                       'startingHealth':5 if hero=='bulwark' else 3}}]}}

def members(cases):
    entries={'playtester-summary.json':json.dumps(cases)}
    for raw in cases:
        ident=raw['identity']
        label=f"playtester-{ident['theme']}-{ident['seed']}-{ident['heroClass']}"
        entries[label+'.json']=json.dumps(raw)
        row=raw['snapshot']['attempts'][0]
        entries[label+'.csv']=','.join(FIELDS)+'\n'+','.join(str(row[k]) for k in FIELDS)+'\n'
    return entries

class BrowserEvidenceTests(unittest.TestCase):
    def read(self,entries,expected=None,digest=None):
        with tempfile.TemporaryDirectory() as d:
            archive=Path(d)/'evidence.zip'
            with ZipFile(archive,'w') as z:
                for name,data in entries.items():
                    z.writestr(name,data)
            return load_bundle(archive,digest or hashlib.sha256(archive.read_bytes()).hexdigest(),
                               REV,123,expected)
    def test_completed_and_incomplete_kept_separate(self):
        rows=[fixture(),fixture('bulwark','ember',17,False)]
        result=self.read(members(rows),[CASE,'ember-17-bulwark'])
        self.assertEqual((result['validation'],result['stages'],result['completed']),('PASS',2,1))
        self.assertEqual(result['outcomes'][CASE],'COMPLETED')
        self.assertEqual(result['outcomes']['ember-17-bulwark'],'STUCK')
        self.assertEqual(result['status'],'NOT_VERIFIED')
        self.assertFalse(result['promotion_authorized'])
        self.assertFalse(result['producer_authenticated'])
        self.assertFalse(result['full_campaign_verified'])

    def test_wrong_digest_and_coverage(self):
        with self.assertRaises(ValueError):
            self.read(members([fixture()]),digest='0'*64)
        with self.assertRaises(ValueError):
            self.read(members([fixture()]),expected=[CASE,'ember-17-bulwark'])

    def test_wrong_actual_identity_or_fabricated_completion(self):
        changes=[
            lambda r:r['snapshot']['attempts'][0]['context'].update(hero='strider'),
            lambda r:r['snapshot']['attempts'][0]['context'].update(seed=41),
            lambda r:r['snapshot']['attempts'][0]['context'].update(theme='twilight'),
            lambda r:r['snapshot']['attempts'][0].update(reason='stopped'),
            lambda r:r['snapshot']['attempts'][0].update(frames=999),
            lambda r:r['result'].update(bossHealth=1),
            lambda r:r.update(full_campaign_verified=True),
            lambda r:r['snapshot'].update(producer_authenticated=True),
            lambda r:r['snapshot'].update(overflow=True),
            lambda r:r['snapshot']['attempts'][0].update(landings=13),
        ]
        for change in changes:
            row=fixture();change(row)
            with self.subTest(change=change),self.assertRaises(ValueError):
                self.read(members([row]))

    def test_cross_file_disagreement_and_omissions(self):
        for alteration in ('csv','json','missing','extra'):
            entries=members([fixture()])
            stem='playtester-'+CASE
            if alteration=='csv':
                entries[stem+'.csv']=entries[stem+'.csv'].replace('12,10','13,10')
            elif alteration=='json':
                copy_row=fixture();copy_row['result']['deaths']=2
                entries[stem+'.json']=json.dumps(copy_row)
            elif alteration=='missing':
                del entries[stem+'.csv']
            else:
                entries['playtester-forest-99-strider.csv']='unexpected'
            with self.subTest(alteration=alteration),self.assertRaises((ValueError,KeyError)):
                self.read(entries)
    def test_duplicate_identity(self):
        with self.assertRaises(ValueError):
            self.read(members([fixture(),copy.deepcopy(fixture())]))

if __name__=='__main__':
    unittest.main()

class CampaignEvidenceTests(unittest.TestCase):
    def campaign(self):
        expected=[{'seed':42,'theme':'forest','heroClass':'skybound'},
                  {'seed':101,'theme':'ember','heroClass':'skybound'},
                  {'seed':303,'theme':'twilight','heroClass':'skybound'}]
        stages=[]; attempts=[]
        for i,ident in enumerate(expected):
            raw=fixture(ident['heroClass'],ident['theme'],ident['seed'])
            stage_id=dict(ident,stage=i,rootSeed=42,rootTheme='forest',count=3)
            stages.append({'identity':stage_id,'result':raw['result']})
            row=raw['snapshot']['attempts'][0]
            row['attempt_id']=f'attempt-{i+1}'
            row['context'].update(stage=i,rootSeed=42,rootTheme='forest')
            attempts.append(row)
        campaign={'kind':'sequential-input-only-campaign-attempt','full_campaign_verified':True,
                  'stages_completed':3,'result':{'status':'COMPLETED','completed':True,'stages':stages},
                  'snapshot':dict(fixture()['snapshot'],attempts=attempts)}
        return campaign,expected

    def test_completed_campaign_is_advisory_only(self):
        from platform_playtester_ingest import assess_campaign
        campaign,expected=self.campaign()
        result=assess_campaign(campaign,expected,'precision')
        self.assertEqual(result['consistent_completed_stages'],3)
        self.assertFalse(result['full_campaign_verified'])
        self.assertFalse(result['promotion_authorized'])
        self.assertEqual(result['status'],'NOT_VERIFIED')

    def test_campaign_accepts_valid_carried_health_without_proving_continuity(self):
        from platform_playtester_ingest import assess_campaign
        campaign,expected=self.campaign()
        campaign['snapshot']['attempts'][1]['context']['startingHealth']=2
        result=assess_campaign(campaign,expected,'precision')
        self.assertEqual(result['consistent_completed_stages'],3)
        self.assertFalse(result['carry_health_continuity_verified'])
        self.assertFalse(result['promotion_authorized'])

    def test_campaign_rejects_impossible_starting_health(self):
        from platform_playtester_ingest import assess_campaign
        for index,health in ((0,2),(1,1),(2,4),(1,True)):
            campaign,expected=self.campaign()
            campaign['snapshot']['attempts'][index]['context']['startingHealth']=health
            with self.subTest(stage=index,health=health),self.assertRaises(ValueError):
                assess_campaign(campaign,expected,'precision')

    def test_inconsistent_campaign_rejected(self):
        from platform_playtester_ingest import assess_campaign
        changes=[
            lambda r:r['result']['stages'].reverse(),
            lambda r:r['result']['stages'][1]['identity'].update(seed=999),
            lambda r:r['result']['stages'][1]['identity'].update(stage=True),
            lambda r:r['result']['stages'][1]['result'].update(bossHealth=1),
            lambda r:r['snapshot']['attempts'][1]['context'].update(rootSeed=88),
            lambda r:r['snapshot']['attempts'][1].update(attempt_id='attempt-1'),
            lambda r:r['snapshot']['attempts'][1].update(reason='stopped'),
            lambda r:r['snapshot']['attempts'][1].update(frames=999),
            lambda r:r['snapshot'].update(overflow=True),
            lambda r:r.update(stages_completed=True),
        ]
        for change in changes:
            campaign,expected=self.campaign();change(campaign)
            with self.subTest(change=change),self.assertRaises(ValueError):
                assess_campaign(campaign,expected,'precision')
        campaign,expected=self.campaign()
        with self.assertRaises(ValueError):
            assess_campaign(campaign,expected[::-1],'precision')
        with self.assertRaises(ValueError):
            assess_campaign(campaign,expected,'momentum')

    def test_opt_in_bundle_campaign(self):
        c,expected=self.campaign()
        entries=members([fixture()])
        entries['campaign-playtester-summary.json']=json.dumps(c)
        with tempfile.TemporaryDirectory() as d:
            archive=Path(d)/'evidence.zip'
            with ZipFile(archive,'w') as z:
                for name,data in entries.items(): z.writestr(name,data)
            digest=hashlib.sha256(archive.read_bytes()).hexdigest()
            legacy=load_bundle(archive,digest,REV,123,[CASE])
            self.assertNotIn('campaign_advisory',legacy)
            result=load_bundle(archive,digest,REV,123,[CASE],
                               expected_campaign=expected,expected_campaign_profile='precision')
            self.assertEqual(result['campaign_advisory']['consistent_completed_stages'],3)
            self.assertFalse(result['full_campaign_verified'])
            self.assertFalse(result['promotion_authorized'])
