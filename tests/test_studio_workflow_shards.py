"""Independent coverage guard for the three Studio CI shards.

The hashes were taken from the complete pre-sharding commands. A future
addition must update these inventory checks deliberately alongside its tests;
removing or repeating an existing command cannot silently pass this guard.
No external dependency, network, or browser is needed for these checks.
"""
from hashlib import sha256
from itertools import product
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = (ROOT / '.github/workflows/studio.yml').read_text(encoding='utf-8')
BROWSER_SHA256 = '2990b31b09244d6cc5faf80c2e346b5a098b6c74459e5f5439f814b11b0aeb69'
NODE_SHA256 = '169ea1ea13328d05c861fb472e8d0b10a31b1dda89fa6932d2162d39ca0ea9cb'


def digest(names):
    return sha256('\n'.join(sorted(names)).encode()).hexdigest()


def commands(block):
    """The deliberately flat, explicit run block below each final step."""
    lines=block.split('        run: |\n',1)[1].split('\n      - name:',1)[0].splitlines()
    return '\n'.join(line[10:] for line in lines if line.startswith('          '))


class StudioWorkflowShardsTests(unittest.TestCase):
    def test_exact_script_coverage(self):
        static, remaining = WORKFLOW.split('  studio-browser:\n',1)
        browser, aggregate = remaining.split('  studio-preflight:\n',1)
        names = re.findall(r'^ {14}(\w+_browser\.py)$', browser, re.M)
        groups = re.findall(r'^ {10}- shard: ([ABC])\n {12}scripts: >-\n((?: {14}\w+_browser\.py\n)+)', browser, re.M)
        self.assertEqual([label for label,_ in groups], list('ABC'))
        self.assertEqual([len(re.findall(r'\w+_browser\.py',group)) for _,group in groups], [23,23,23])
        self.assertEqual(len(names),69)
        self.assertEqual(len(set(names)),69)
        self.assertEqual(digest(names), BROWSER_SHA256)
        self.assertEqual(names.count('sdk_browser.py'),1)
        node = re.findall(r'^\s+node tests/(.+\.cjs)$',static,re.M)
        self.assertEqual(len(node),105)
        self.assertEqual(len(set(node)),105)
        self.assertEqual(digest(node), NODE_SHA256)
        self.assertEqual(static.count("python tests/archipel_des_lagunes_oracle.py"),1)
        for name in names+node:
            self.assertTrue((ROOT/'tests'/name).is_file(),name)
        for name in names:
            self.assertIn('sandboxed_chromium',(ROOT/'tests'/name).read_text(encoding='utf-8'),name)
        self.assertIn('name: studio-browser (${{ matrix.shard }})',browser)
        self.assertIn('fail-fast: false',browser)
        self.assertIn('max-parallel: 3',browser)
        self.assertNotIn('continue-on-error', WORKFLOW)
        self.assertIn('needs: [studio-static, studio-browser]',aggregate)
        self.assertIn('if: ${{ always() }}',aggregate)
        self.assertIn('STATIC_RESULT: ${{ needs.studio-static.result }}',aggregate)
        self.assertIn('BROWSER_RESULT: ${{ needs.studio-browser.result }}',aggregate)
        self.assertIn('      - name: Require all Studio checks\n        if: ${{ !cancelled() }}',aggregate)
        self.assertIn('      - name: Fail cancelled workflow\n        if: ${{ cancelled() }}',aggregate)
        # Status check functions are valid in GitHub Actions if conditions,
        # not in env expressions. Catch the previous invalid workflow syntax.
        for line in WORKFLOW.splitlines():
            if re.search(r'\$\{\{[^}]*\b(?:always|cancelled|success|failure)\(\)',line):
                self.assertTrue(line.strip().startswith('if:'),line)
        # Exercise the actual runner block with a dummy interpreter only, never
        # bypass or substitute the real browser launcher in a CI game test.
        runner = commands(browser.split('      - name: Test reviewed first-party games and SDK on mobile and desktop\n',1)[1].split('\n  # Preserve',1)[0])
        with tempfile.TemporaryDirectory() as folder:
            binpath=Path(folder)/'python'
            binpath.write_text('#!/bin/bash\nprintf "%s|%s\\n" "$1" "${PYTHONPATH-unset}" >> "$STUDIO_CAPTURE"\nif [[ "$1" = "${STUDIO_FAIL-unset}" ]]; then exit 7; fi\n',encoding='utf-8')
            binpath.chmod(0o700)
            log=Path(folder)/'capture'; env={**os.environ,'PATH':folder+os.pathsep+os.environ.get('PATH',''),'STUDIO_CAPTURE':str(log),'PYTHONPATH':'baseline'}
            for _,group in groups:
                group_names=re.findall(r'\w+_browser\.py',group)
                log.write_text('',encoding='utf-8')
                env['STUDIO_SCRIPTS']=' '.join(group_names)
                self.assertEqual(subprocess.run(['bash','-c',runner],env=env,capture_output=True,timeout=10).returncode,0)
                self.assertEqual(log.read_text().splitlines(),[f'tests/{name}|'+('.' if name=='sdk_browser.py' else 'baseline') for name in group_names])
                log.write_text('',encoding='utf-8')
                failed=subprocess.run(['bash','-c',runner],env={**env,'STUDIO_FAIL':f'tests/{group_names[0]}'},capture_output=True,timeout=10)
                self.assertEqual(failed.returncode,7)
                self.assertEqual(len(log.read_text().splitlines()),1)
            for empty in ('','   ',None):
                with self.subTest(empty_shard=empty):
                    log.write_text('',encoding='utf-8')
                    empty_env={**env}
                    if empty is None:
                        empty_env.pop('STUDIO_SCRIPTS',None)
                    else:
                        empty_env['STUDIO_SCRIPTS']=empty
                    result=subprocess.run(['bash','-c',runner],env=empty_env,capture_output=True,timeout=10)
                    self.assertNotEqual(result.returncode,0)
                    self.assertEqual(log.read_text(),'')

    def test_aggregate_requires_both_success(self):
        aggregate=WORKFLOW.split('  studio-preflight:\n',1)[1]
        gate, cancellation = aggregate.split('      - name: Fail cancelled workflow\n',1)
        runner=commands(gate); cancelled_runner=commands(cancellation)
        self.assertEqual(cancelled_runner,'exit 1')
        # Exercise every meaningful result combination, including missing
        # results, not just the successful path.
        states=('success','failure','cancelled','skipped','')
        # GitHub supplies a boolean to the mutually exclusive conditions.
        # Model that selection and execute the exact selected shell block.
        for static,browser,cancelled in product((*states,None),(*states,None),(True,False)):
            with self.subTest(static=static,browser=browser,cancelled=cancelled):
                env={**os.environ}
                for name,value in [('STATIC_RESULT',static),('BROWSER_RESULT',browser)]:
                    if value is None:
                        env.pop(name,None)
                    else:
                        env[name]=value
                selected=cancelled_runner if cancelled else runner
                result=subprocess.run(['bash','-c',selected],env=env,capture_output=True,timeout=10)
                self.assertEqual(result.returncode==0,static==browser=='success' and not cancelled)
