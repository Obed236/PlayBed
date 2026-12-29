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
BROWSER_SHA256 = '3a2038f8e06e6bdfea1d74b5a3c3006432fde173eb6b8616976f9f392a4f7e2b'
NODE_SHA256 = 'b28a5da14b3be00ef8018a97b51b53416571078249f8478c254b2ec4b06c9e4e'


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
        self.assertEqual([len(re.findall(r'\w+_browser\.py',group)) for _,group in groups], [26,26,26])
        self.assertEqual(len(names),78)
        self.assertEqual(len(set(names)),78)
        self.assertEqual(names.count("chemin_des_nombres_browser.py"), 1)
        self.assertEqual(names.count("telegraphe_des_lucioles_browser.py"), 1)
        self.assertEqual(digest(n for n in names if n not in {"chemin_des_nombres_browser.py","telegraphe_des_lucioles_browser.py"}), BROWSER_SHA256)
        self.assertEqual(names.count('sdk_browser.py'),1)
        node = re.findall(r'^\s+node tests/(.+\.cjs)$',static,re.M)
        batch200 = {'eclat_repere_dom.cjs', 'quai_suspendu_logic.cjs', 'etoiles_des_secteurs_dom.cjs', 'reliefs_en_projection_logic.cjs', 'passages_divisibles_dom.cjs', 'malles_du_depart_dom.cjs', 'vitraux_fragmentes_logic.cjs', 'monnaie_du_comptoir_logic.cjs', 'galaxies_symetriques_dom.cjs', 'vigies_du_marche_logic.cjs', 'galaxies_symetriques_logic.cjs', 'boucle_du_robot_dom.cjs', 'tri_des_wagons_dom.cjs', 'lanternes_du_ravin_dom.cjs', 'reliefs_en_projection_dom.cjs', 'tour_du_potier_logic.cjs', 'point_de_fuite_logic.cjs', 'dominos_du_registre_dom.cjs', 'pyramide_des_ecarts_logic.cjs', 'dalles_du_givre_logic.cjs', 'juste_instant_logic.cjs', 'pyramide_des_ecarts_dom.cjs', 'eclat_repere_logic.cjs', 'lanternes_du_ravin_logic.cjs', 'juste_instant_dom.cjs', 'vigies_du_marche_dom.cjs', 'passages_divisibles_logic.cjs', 'dalles_du_givre_dom.cjs', 'malles_du_depart_logic.cjs', 'tri_des_wagons_logic.cjs', 'tissage_des_rubans_logic.cjs', 'monnaie_du_comptoir_dom.cjs', 'tissage_des_rubans_dom.cjs', 'etoiles_des_secteurs_logic.cjs', 'boucle_du_robot_logic.cjs', 'dominos_du_registre_logic.cjs'}
        self.assertEqual(len(batch200),36)
        self.assertTrue(batch200 <= set(node))
        self.assertEqual(len(node),126+len(batch200))
        self.assertEqual(len(set(node)),126+len(batch200))
        chemin = {"chemin_des_nombres_logic.cjs", "chemin_des_nombres_dom.cjs"}
        self.assertTrue(chemin <= set(node))
        self.assertEqual(node.count("telegraphe_des_lucioles_logic.cjs"),1)
        self.assertEqual(node.count("telegraphe_des_lucioles_dom.cjs"),1)
        self.assertEqual(digest(n for n in node if n not in chemin | batch200 | {"telegraphe_des_lucioles_logic.cjs","telegraphe_des_lucioles_dom.cjs"}), NODE_SHA256)
        self.assertEqual(static.count("python tests/archipel_des_lagunes_oracle.py"),1)
        for name in names+node:
            self.assertTrue((ROOT/'tests'/name).is_file(),name)
        for name in names:
            self.assertIn('sandboxed_chromium',(ROOT/'tests'/name).read_text(encoding='utf-8'),name)
        # GitHub's protected check context includes both matrix values. Pin
        # the historical strings literally (including spaces/order) and keep
        # new scenarios in required steps of the same four matrix jobs.
        ci = (ROOT / '.github/workflows/ci.yml').read_text(encoding='utf-8')
        app_job = ci.split('  new-games-browser:\n',1)[1]
        matrix_header = '    runs-on: ubuntu-24.04\n    timeout-minutes: 35\n    strategy:\n      fail-fast: false\n      matrix:\n        include:\n'
        packs = re.findall(r'^ {10}- pack: (\w+)\n {12}scripts: "([^"]+)"$', app_job, re.M)
        historical = [
            ('strategy', 'classics_browser.py naval_cards_browser.py board_games_plus_browser.py abstract_games_browser.py room_hub_browser.py'),
            ('puzzles', 'classic_puzzle_browser.py brain_games_browser.py puzzle_plus_browser.py word_logic_browser.py general_games_browser.py'),
            ('tabletop', 'tabletop_browser.py card_classics_browser.py casual_browser.py arcade_51_browser.py'),
            ('party', 'party_social_browser.py party_group_browser.py party_extra_browser.py'),
        ]
        self.assertEqual(packs, historical)
        matrix_decl = matrix_header + ''.join(f'          - pack: {pack}\n            scripts: "{scripts}"\n' for pack,scripts in historical)
        self.assertEqual(app_job.split('    steps:\n',1)[0], matrix_decl)
        self.assertNotIn('continue-on-error', app_job)
        self.assertIn('      - uses: actions/setup-python@v6\n        with:\n          python-version: "3.13"', app_job)
        self.assertIn('      - run: python -m playwright install --with-deps chromium', app_job)
        scenarios = [
            ('Guest active room resume checks', 'strategy', 'guest_active_resume_browser.py'),
            ('Guest lost response checks', 'strategy', 'guest_lost_response_browser.py'),
            ('Party room resume checks', 'party', 'party_resume_browser.py'),
            ('Studio theme preference checks', 'puzzles', 'studio_theme_browser.py'),
            ('Four Studio integrated visual proofs', 'puzzles', 'studio_four_integrated_browser.py'),
            ('Chemin des nombres integrated guest proof', 'tabletop', 'chemin_des_nombres_integrated_browser.py'),
            ('Telegraphe des lucioles integrated guest proof', 'party', 'telegraphe_des_lucioles_integrated_browser.py'),
        ]
        self.assertIn("      - name: Twenty Studio games integrated guest and layout proof\n        env:\n          BATCH200_PACK: ${{ matrix.pack }}\n        run: PYTHONPATH=. python tests/batch200_integrated_browser.py", app_job)
        self.assertEqual(ci.count("python tests/batch200_integrated_browser.py"), 1)
        batch_script = (ROOT / "tests/batch200_integrated_browser.py").read_text(encoding="utf-8")
        self.assertIn("sandboxed_chromium", batch_script)
        self.assertIn("Twenty Studio games integrated guest and layout proof", app_job)
        batch_encryption = app_job.split("      - name: Encrypt Batch200 visual proof", 1)[1]
        self.assertIn("openssl cms -encrypt -aes-256-gcm -binary -outform DER", batch_encryption)
        self.assertIn("tests/fixtures/batch200_visual_proof_cert.pem", batch_encryption)
        self.assertIn("path: /tmp/playbed-batch200-proof-sealed/proof.cms", batch_encryption)
        self.assertNotIn("path: /tmp/playbed-batch200-proof/", batch_encryption)
        self.assertIn("retention-days: 2", batch_encryption)
        scenario_runs = {}
        for title, pack, name in scenarios:
            matched = re.findall(r'^      - name: '+re.escape(title)+r"\n        if: matrix.pack == '([^']+)'\n        run: ([^\n]+)$", app_job, re.M)
            self.assertEqual(matched, [(pack, 'PYTHONPATH=. python tests/'+name)])
            self.assertEqual(ci.count('python tests/'+name), 1)
            self.assertIn('sandboxed_chromium', (ROOT/'tests'/name).read_text(encoding='utf-8'))
            scenario_runs[name] = (pack, matched[0][1])
        # Preserve the prior effective pack inventories (including the three
        # guest/Party scripts formerly in matrix.scripts), plus theme separately.
        expected_counts = [7, 5, 4, 4]
        expected_hashes = ['44c9d62b91619db6c6557d7b52f003b9fb659412ebeca737bb152fa6e2cddbb2', '558920c1ff602740bb683086187ae3c4a1d8dafd8ac4a79d69a5828f33baabf6', '27eb6f7e01153083db5adb3ce894b6b031270e7250c0e85e4b5b1ffca8e9afe7', '251f33515e7eb6d83a9abd6f085a1f72c4f18957aed8d3c02a96a95773afeb05']
        all_scripts = []
        for (label, scripts), count, checksum in zip(packs, expected_counts, expected_hashes):
            commands_in_pack = scripts.split()+[name for name,(pack,_) in scenario_runs.items() if pack==label and name not in ('studio_theme_browser.py','studio_four_integrated_browser.py','chemin_des_nombres_integrated_browser.py','telegraphe_des_lucioles_integrated_browser.py')]
            self.assertEqual(len(commands_in_pack), count, label)
            self.assertEqual(sha256('\n'.join(commands_in_pack).encode()).hexdigest(), checksum, label)
            all_scripts.extend(commands_in_pack)
        self.assertEqual(len(set(all_scripts)), len(all_scripts))
        for name in ('guest_active_resume_browser.py', 'guest_lost_response_browser.py', 'party_resume_browser.py'):
            self.assertEqual(all_scripts.count(name), 1)
        self.assertEqual(node.count('studio_theme_dom.cjs'), 1)
        # Exercise the exact historical pack loop and explicit required step
        # commands with a dummy interpreter, including failure propagation.
        # This models GitHub's shell/pack selection, not the real browser.
        app_runner = commands(app_job.split('      - name: Test full game pack in Chromium\n',1)[1])
        with tempfile.TemporaryDirectory() as folder:
            binpath=Path(folder)/'python'
            binpath.write_text('#!/bin/bash\nprintf "%s|%s\\n" "$1" "${PYTHONPATH-unset}" >> "$APP_CAPTURE"\nif [[ "$1" = "${APP_FAIL-unset}" ]]; then exit 7; fi\n',encoding='utf-8')
            binpath.chmod(0o700)
            log=Path(folder)/'capture'; env={**os.environ,'PATH':folder+os.pathsep+os.environ.get('PATH',''),'APP_CAPTURE':str(log),'PYTHONPATH':'baseline'}
            for label,scripts in packs:
                with self.subTest(app_pack=label):
                    log.write_text('',encoding='utf-8'); env['SCRIPTS']=scripts
                    self.assertEqual(subprocess.run(['bash','-e','-c',app_runner],env=env,capture_output=True,timeout=10).returncode,0)
                    self.assertEqual(log.read_text().splitlines(),['tests/'+name+'|.' for name in scripts.split()])
                    log.write_text('',encoding='utf-8')
                    failed=subprocess.run(['bash','-e','-c',app_runner],env={**env,'APP_FAIL':'tests/'+scripts.split()[0]},capture_output=True,timeout=10)
                    self.assertEqual(failed.returncode,7);self.assertEqual(len(log.read_text().splitlines()),1)
                    log.write_text('',encoding='utf-8')
                    selected=[(name,run) for name,(pack,run) in scenario_runs.items() if pack==label]
                    for name,run in selected:
                        self.assertEqual(subprocess.run(['bash','-e','-c',run],env=env,capture_output=True,timeout=10).returncode,0)
                    self.assertEqual(log.read_text().splitlines(),['tests/'+name+'|.' for name,_ in selected])
                    for name,run in selected:
                        result=subprocess.run(['bash','-e','-c',run],env={**env,'APP_FAIL':'tests/'+name},capture_output=True,timeout=10)
                        self.assertEqual(result.returncode,7,name)
        # The source repository is public; the only uploaded proof is an
        # authenticated encrypted CMS envelope, never a PNG or plaintext ZIP.
        self.assertIn("openssl cms -encrypt -aes-256-gcm -binary -outform DER", app_job)
        self.assertIn("path: /tmp/playbed-four-proof-sealed/proof.cms", app_job)
        self.assertNotIn("path: /tmp/playbed-four-proof/", app_job)
        self.assertIn("retention-days: 2", app_job)
        chemin = app_job.split("      - name: Encrypt Chemin des nombres visual proof",1)[1].split("      - name: QA editorial",1)[0]
        self.assertIn("openssl cms -encrypt -aes-256-gcm -binary -outform DER", chemin)
        self.assertIn("tests/fixtures/chemin_visual_proof_cert.pem", chemin)
        self.assertIn("path: /tmp/playbed-chemin-proof-sealed/proof.cms", chemin)
        self.assertNotIn("path: /tmp/playbed-chemin-proof/", chemin)
        self.assertIn("retention-days: 2", chemin)
        telegraphe = app_job.split("      - name: Encrypt Telegraphe des lucioles visual proof",1)[1].split("      - name: Additional party",1)[0]
        self.assertIn("openssl cms -encrypt -aes-256-gcm -binary -outform DER", telegraphe)
        self.assertIn("tests/fixtures/telegraphe_visual_proof_cert.pem", telegraphe)
        self.assertIn("path: /tmp/playbed-telegraphe-proof-sealed/proof.cms", telegraphe)
        self.assertNotIn("path: /tmp/playbed-telegraphe-proof/", telegraphe)
        self.assertIn("retention-days: 2", telegraphe)
        self.assertTrue((ROOT/"tests/fixtures/telegraphe_visual_proof_cert.pem").is_file())
        self.assertTrue((ROOT/"tests/fixtures/chemin_visual_proof_cert.pem").is_file())
        self.assertTrue((ROOT/"tests/fixtures/studio_four_proof_cert.pem").is_file())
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
