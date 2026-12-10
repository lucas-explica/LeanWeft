import importlib.util
from pathlib import Path
import unittest
import tempfile

spec=importlib.util.spec_from_file_location('lw_evidence', Path(__file__).resolve().parents[1]/'tools/evidence_report.py')
m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)

def meta(**kw):
    return dict(version='1',scope='src',config_sha256='a'*64,revision='rev',complete=True,exit_code=0,**kw)

class EvidenceTests(unittest.TestCase):
    def test_ruff_summary_omits_source(self):
        r=m.summarize('ruff',[dict(code='F401',message='PRIVATE SOURCE',filename='/private/path'),dict(code='F401',message='secret')]);self.assertEqual(r,{'diagnostics':2,'top_rules':{'F401':2}})
    def test_eslint(self):
        r=m.summarize('eslint',[{'messages':[{'severity':2,'ruleId':'no-unused-vars'},{'severity':1,'ruleId':'x'}]}]);self.assertEqual((r['errors'],r['warnings']),(1,1))
    def test_knip_current_and_legacy(self):
        a=m.summarize('knip',{'issues':[{'file':'a','files':[{'name':'a'}],'exports':[{'name':'x'}],'owners':[]}]})
        b=m.summarize('knip',{'files':['a'],'issues':[{'file':'a','exports':[{'name':'x'}]}]});self.assertEqual(a,b);self.assertEqual(a['reported_issues'],2)
    def test_jscpd(self):
        r=m.summarize('jscpd',{'statistics':{'total':{'sources':10,'lines':100,'clones':2,'duplicatedLines':5,'percentage':5}}});self.assertEqual(r['duplicated_line_percent'],5)
    def test_delta_and_no_quality_claim(self):
        r=m.compare('ruff',[dict(code='F401',message='a')],[],meta(),meta());self.assertEqual(r['delta']['diagnostics'],-1);self.assertFalse(r['quality_proven'])
    def test_incompatible_or_incomplete(self):
        for changes in ({'scope':'other'},{'version':'2'},{'config_sha256':'b'*64},{'complete':False},{'exit_code':2}):
            b=meta();b.update(changes)
            with self.assertRaises(ValueError):m.compare('ruff',[],[],meta(),b)
    def test_fatal_not_clean(self):
        with self.assertRaises(ValueError):m.evidence('eslint',[{'messages':[{'severity':2,'ruleId':None,'fatal':True}]}],meta())
    def test_invalid_shape_and_negative(self):
        for tool,data in [('ruff',{}),('knip',{'issues':[{'file':'a','unrecognized':[]}]}),('jscpd',{'statistics':{'total':{'sources':-1,'lines':1,'clones':0,'duplicatedLines':0,'percentage':0}}})]:
            with self.assertRaises(ValueError):m.summarize(tool,data)
    def test_bounded_input(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'big.json';p.write_bytes(b' '* (m.MAX_BYTES+1))
            with self.assertRaises(ValueError):m.load(p)

class SarifTests(unittest.TestCase):
    def report(self, name='Roslyn', version='1', results=None):
        return {'version':'2.1.0','runs':[{'tool':{'driver':{'name':name,'version':version}},'results':results if results is not None else []}]}
    def test_compact_summary(self):
        r=m.summarize('sarif',self.report(results=[{'level':'warning','ruleId':'CA1234','message':{'text':'PRIVATE'},'locations':[{'path':'private'}]},{'ruleId':'X'}]))
        self.assertEqual((r['results'],r['warning'],r['unspecified']),(2,1,1));self.assertNotIn('PRIVATE',str(r))
    def test_different_producer_refused(self):
        for d in (self.report('Other'),self.report(version='2')):
            with self.assertRaises(ValueError):m.compare('sarif',self.report(),d,meta(),meta())
    def test_failed_invocation_refused(self):
        d=self.report();d['runs'][0]['invocations']=[{'executionSuccessful':False}]
        with self.assertRaises(ValueError):m.summarize('sarif',d)
    def test_empty_runs_and_missing_results_refused(self):
        d=self.report();del d['runs'][0]['results']
        for bad in (d,{'version':'2.1.0','runs':[]}):
            with self.assertRaises((ValueError,KeyError)):m.summarize('sarif',bad)
    def test_comparable_reports(self):
        r=m.compare('sarif',self.report(results=[{'level':'error'}]),self.report(),meta(),meta())
        self.assertEqual(r['delta']['results'],-1);self.assertFalse(r['quality_proven'])
