"""Offline bundle contract tests. No Docker or provider requests."""
import copy
import importlib.util
import json
import os
import shutil
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CONTRIB = Path(__file__).resolve().parents[1] / 'contrib'
SPEC = importlib.util.spec_from_file_location('validate_bundle', CONTRIB / 'validate_bundle.py')
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)


def make_bundle(root):
    """Build synthetic evidence against current source hashes, not stale snapshots."""
    generation = {'max_tokens': 32768, 'thinking': {'type': 'adaptive'},
                  'output_config': {'effort': 'xhigh'}}
    source = 'https://opencode.ai/docs/go/'
    reasoning = {key: generation[key] for key in ('thinking', 'output_config')}
    model = {'id': 'community-model', 'model': 'synthetic-fixture',
             'response_model': 'synthetic-fixture', 'provider': 'go', 'api': 'messages',
             'base_url': 'https://opencode.ai/zen/go/v1', 'api_key_env': 'KEYGEN_CONTRIB_API_KEY',
             'generation': generation,
             'tier': {'level': 'xhigh', 'reasoning': reasoning,
                      'spec_sha256': validator.campaign.digest(
                          {'source': source, 'level': 'xhigh', 'generation': generation})}}
    base = 'sha256:' + '3' * 64
    environment = {'contract': validator.contract(), 'model': model, 'handle': 'fixture',
                   'tier_source': source, 'base_layers': [base],
                   'images': {'agent': 'sha256:' + '1' * 64, 'visualizer': 'sha256:' + '2' * 64},
                   'image_details': {key: {'architecture': 'amd64', 'os': 'linux', 'layers': [base]}
                                     for key in ('agent', 'visualizer')},
                   'runtime': {'system': 'Linux', 'architecture': 'x86_64', 'python': '3.11', 'docker': '27.0'},
                   'packages': [['mini-swe-agent', '2.4.6']]}
    root.mkdir()
    for ordinal, attempt in enumerate(validator.ATTEMPTS, 1):
        directory = root / attempt
        directory.mkdir()
        failed = ordinal == 3
        status = {'status': 'INFRA_ERROR' if failed else 'RENDERED_UNSCORED',
                  'attempt_id': attempt, 'repetition': ordinal, 'model': model,
                  'started_at': 1000.0 + ordinal, 'finished_at': 1001.0 + ordinal, 'wall_seconds': 1.0,
                  'totals': {'requests': 0 if failed else 1, 'prompt_tokens': 0, 'completion_tokens': 0,
                             'reasoning_tokens': 0, 'usage_unknown': 0},
                  'eligible': not failed, 'failure_category': 'INFRA' if failed else None,
                  'model_failure': False, 'tune_present': not failed}
        trajectory = ({'messages': [], 'evidence_unavailable': True} if failed else
                      {'messages': [{'role': 'assistant', 'content': 'Synthetic test evidence'}]})
        validator.write_json(directory / 'status.json', status)
        validator.write_json(directory / 'environment.json', environment)
        validator.write_json(directory / 'trajectory.json', trajectory)
        (directory / 'transport.jsonl').write_text('' if failed else json.dumps(
            {'event': 'request', 'settings': reasoning}) + '\n')
        if not failed:
            # Format validation checks the signature; trusted rendering checks the module.
            (directory / 'tune.xm').write_bytes(b'Extended Module: ' + b'\0' * 64)
    validator.seal(root, {'schema': 'keygen-community-1', 'attempts': validator.ATTEMPTS,
                          'environment': environment})
    return root


class ContribTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.bundle = make_bundle(Path(temporary.name) / 'bundle')

    def reseal(self):
        validator.seal(self.bundle, json.loads((self.bundle / 'manifest.json').read_text()))

    def mutate_json(self, name, mutate):
        path = self.bundle / name
        value = json.loads(path.read_text())
        mutate(value)
        validator.write_json(path, value)
        self.reseal()

    def test_historical_sources_require_exact_pins(self):
        manifest_path = self.bundle / 'manifest.json'
        manifest = json.loads(manifest_path.read_text())
        environment = manifest['environment']
        old_sources = dict(environment['contract']['sources'])
        old_sources['run.py'] = 'a' * 64
        environment['contract']['sources'] = old_sources
        for attempt in validator.ATTEMPTS:
            validator.write_json(self.bundle / attempt / 'environment.json', environment)
        validator.seal(self.bundle, manifest)
        with self.assertRaisesRegex(ValueError, 'Frozen prompt'):
            validator.validate(self.bundle)
        validator.validate(self.bundle, historical_sources=old_sources)
        with self.assertRaisesRegex(ValueError, 'Frozen prompt'):
            validator.validate(self.bundle, historical_sources={**old_sources, 'run.py': 'b' * 64})
        environment['contract']['limits']['turns'] = -1
        for attempt in validator.ATTEMPTS:
            validator.write_json(self.bundle / attempt / 'environment.json', environment)
        validator.seal(self.bundle, manifest)
        with self.assertRaisesRegex(ValueError, 'Frozen prompt'):
            validator.validate(self.bundle, historical_sources=old_sources)
        environment['contract']['limits'] = validator.contract()['limits']
        for attempt in validator.ATTEMPTS:
            validator.write_json(self.bundle / attempt / 'environment.json', environment)
        validator.seal(self.bundle, manifest)
        (self.bundle / 'attempt-1' / 'trajectory.json').write_text('{}')
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            validator.validate(self.bundle, historical_sources=old_sources)

    def test_historical_policy_rejects_unapproved_manifest(self):
        root = Path(__file__).resolve().parents[2]
        sys.path.insert(0, str(root / 'web/classic'))
        from build_from_runs import build_from_runs
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary)
            shutil.copytree(root / 'data/site', stage / 'site')
            policy_path = stage / 'site/publication-policy.json'
            policy = json.loads(policy_path.read_text())
            policy['reviewed_historical_sources']['a' * 64] = {}
            policy_path.write_text(json.dumps(policy))
            with self.assertRaisesRegex(ValueError, 'Historical source pins require an approved ranked bundle'):
                build_from_runs(root / 'runs', stage / 'out', root / 'data/listener-v1-runs.json',
                                site=stage / 'site', no_media=True)

    def test_only_new_or_changed_bundles_are_validated(self):
        root = self.bundle.parent
        base = root / 'base'
        incoming = root / 'incoming'
        (base / 'model').mkdir(parents=True)
        (incoming / 'model').mkdir(parents=True)
        shutil.copytree(self.bundle, base / 'model' / 'old')
        shutil.copytree(self.bundle, incoming / 'model' / 'old')
        shutil.copytree(self.bundle, incoming / 'model' / 'new')
        # A historic contract can differ without invalidating an unchanged bundle.
        for path in (base / 'model' / 'old' / 'manifest.json', incoming / 'model' / 'old' / 'manifest.json'):
            path.write_text('historical contract')
        self.assertEqual(validator.validate_changes(base, incoming), 1)
        (incoming / 'model' / 'old' / 'manifest.json').write_text('modified')
        with self.assertRaises((ValueError, json.JSONDecodeError)):
            validator.validate_changes(base, incoming)

    def test_modified_existing_bundle_must_pass_current_validation(self):
        root = self.bundle.parent
        base = root / 'base'
        incoming = root / 'incoming'
        (base / 'model').mkdir(parents=True)
        (incoming / 'model').mkdir(parents=True)
        shutil.copytree(self.bundle, base / 'model' / 'run')
        shutil.copytree(self.bundle, incoming / 'model' / 'run')
        status = incoming / 'model' / 'run' / 'attempt-1' / 'status.json'
        status.write_text(status.read_text() + ' ')
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            validator.validate_changes(base, incoming)
        validator.seal(incoming / 'model' / 'run', json.loads((self.bundle / 'manifest.json').read_text()))
        self.assertEqual(validator.validate_changes(base, incoming), 1)
        status.unlink()
        with self.assertRaises(ValueError):
            validator.validate_changes(base, incoming)

    def test_changed_bundle_selection_rejects_symlinks(self):
        root = self.bundle.parent
        base = root / 'base'
        incoming = root / 'incoming'
        base.mkdir()
        (incoming / 'model').mkdir(parents=True)
        (incoming / 'model' / 'linked').symlink_to(self.bundle, target_is_directory=True)
        with self.assertRaises(ValueError):
            validator.validate_changes(base, incoming)

    def test_preserves_all_outcomes(self):
        manifest = validator.validate(self.bundle)
        self.assertEqual(manifest['attempts'], ['attempt-1', 'attempt-2', 'attempt-3'])
        self.assertIn('attempt-3/status.json', manifest['files'])
        self.assertNotIn('attempt-3/tune.xm', manifest['files'])

    def test_tampering_and_contract_rejections(self):
        mutations = {
            'prompt': lambda m: m['environment']['contract']['prompt'].update(task='changed'),
            'wall limit': lambda m: m['environment']['contract']['limits'].update(wall_seconds=60),
            'base digest': lambda m: m['environment']['contract'].update(base_image='debian@sha256:' + '0'*64),
            'attempt omission': lambda m: m.update(attempts=['attempt-1']),
            'image tag': lambda m: m['environment']['images'].update(agent='image:latest'),
            'host metadata': lambda m: m['environment'].update(host={'machine': 'private-machine'}),
            'kernel release': lambda m: m['environment']['runtime'].update(release='private-kernel'),
            'unrelated package': lambda m: m['environment']['packages'].append(['company-package', '1.0']),
            'private route': lambda m: m['environment']['model'].update(base_url='https://private.example/v1'),
            'local route': lambda m: m['environment']['model'].update(provider='codex_oauth', base_url='http://127.0.0.1:8080/v1'),
        }
        original = json.loads((self.bundle / 'manifest.json').read_text())
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                manifest = copy.deepcopy(original)
                mutate(manifest)
                validator.write_json(self.bundle / 'manifest.json', manifest)
                with self.assertRaises(ValueError):
                    validator.validate(self.bundle)

    def test_hash_and_links(self):
        path = self.bundle / 'attempt-1/transport.jsonl'
        path.write_text('{}\n')
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            validator.validate(self.bundle)
        path.unlink()
        path.symlink_to(self.bundle / 'attempt-1/status.json')
        with self.assertRaisesRegex(ValueError, 'Links'):
            validator.validate(self.bundle)

    def test_binary_and_split_secret_scan(self):
        path = self.bundle / 'attempt-1/tune.xm'
        path.write_bytes(b'\0' * 65534 + b'sk-' + b'FAKEONLY' * 4)
        self.reseal()
        with self.assertRaisesRegex(ValueError, 'Secret'):
            validator.validate(self.bundle)

    def test_environment_copy_source_is_allowed_but_printing_is_rejected(self):
        for source in ("env = os.environ.copy()", "print(os.environ.copy())"):
            with self.subTest(source=source):
                self.mutate_json('attempt-1/trajectory.json', lambda trajectory: trajectory.update(
                    messages=[{'role': 'assistant', 'content': source}]))
                if source.startswith("print"):
                    with self.assertRaisesRegex(ValueError, 'Secret'):
                        validator.validate(self.bundle)
                else:
                    validator.validate(self.bundle)

    def test_lowercase_user_field_and_ciphertext_do_not_look_like_secrets(self):
        self.mutate_json('attempt-1/trajectory.json', lambda t: t.update(
            messages=[{'role': 'user', 'content': {'user': 'fixture',
                      'encrypted_content': 'akia' + 'a' * 16}}]))
        self.assertIsNotNone(validator.validate(self.bundle))

    def test_uppercase_user_field_and_aws_access_key_remain_rejected(self):
        payloads = (b'{"USER":"fixture"}', b'{"access_key":"AKIA' + b'A' * 16 + b'"}')
        for payload in payloads:
            with self.subTest(payload=payload), self.assertRaisesRegex(ValueError, 'Secret'):
                (self.bundle / 'attempt-1/transport.jsonl').write_bytes(payload + b'\n')
                self.reseal()
                validator.validate(self.bundle)

    def test_missing_tune_requires_failure(self):
        self.mutate_json('attempt-3/status.json', lambda s: s.update(eligible=True, failure_category=None))
        with self.assertRaisesRegex(ValueError, 'Missing trajectory|Failed attempts'):
            validator.validate(self.bundle)

    def test_requested_failure_cannot_drop_evidence(self):
        self.mutate_json('attempt-3/status.json', lambda s: s['totals'].update(requests=1))
        with self.assertRaisesRegex(ValueError, 'Missing trajectory'):
            validator.validate(self.bundle)

    def test_invalid_module_failure_is_preserved(self):
        (self.bundle / 'attempt-1/tune.xm').write_bytes(b'model produced an invalid module')
        self.mutate_json('attempt-1/status.json', lambda s: s.update(
            status='MODEL_FAILED', eligible=False, failure_category='MODEL', model_failure=True))
        manifest = validator.validate(self.bundle)
        self.assertIn('attempt-1/tune.xm', manifest['files'])

    def test_headers_environment_and_private_paths(self):
        payloads = (b'{"Authorization":"Bearer FAKEONLY"}', b'{"x-api-key":"FAKEONLY"}',
                    b'{"OPENAI_API_KEY":"FAKEONLY"}', b'{"PATH":"/usr/bin","HOME":"/private"}',
                    b'{"hostname":"private-machine"}', b'{"username":"private-user"}',
                    b'error opening /home/private-user/run', b'error opening /Users/private-user/run',
                    rb'C:\Users\private-user\run')
        for payload in payloads:
            with self.subTest(payload=payload):
                (self.bundle / 'attempt-1/transport.jsonl').write_bytes(payload + b'\n')
                self.reseal()
                with self.assertRaisesRegex(ValueError, 'Secret|Private'):
                    validator.validate(self.bundle)

    def test_private_documentation_urls(self):
        for url in ('https://localhost/tier', 'https://127.0.0.1/tier',
                    'https://docs.internal/tier', 'https://user:password@example.com/tier',
                    'https://docs.example.com/tier?token=secret', 'https://docs.example.com:8443/tier'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                validator.public_documentation_url(url)

    def test_public_status_excludes_controller_details(self):
        status = json.loads((self.bundle / 'attempt-1/status.json').read_text())
        expected = copy.deepcopy(status)
        status.update(container='private-machine', error='error in /home/private-user/run',
                      archive={'path': '/home/private-user/archive'})
        status['model']['effective_settings'] = {'private': '/home/private-user/config'}
        self.assertEqual(validator.public_status(status), expected)

    def test_unknown_model_timing_is_preserved(self):
        self.mutate_json('attempt-1/status.json', lambda s: s['totals'].update(model_seconds=None, usage_unknown=1))
        manifest = validator.validate(self.bundle)
        self.assertIn('attempt-1/status.json', manifest['files'])
        status = json.loads((self.bundle / 'attempt-1/status.json').read_text())
        self.assertIsNone(validator.public_status(status)['totals']['model_seconds'])

    def test_direct_and_custom_public_route_provenance(self):
        original = json.loads((self.bundle / 'manifest.json').read_text())
        for provider, api, base in (
                ('openai', 'chat', 'https://api.openai.com/v1'),
                ('openai', 'responses', 'https://api.openai.com/v1'),
                ('anthropic', 'messages', 'https://api.anthropic.com/v1'),
                ('custom', 'chat', 'https://api.example.com/custom/v1'),
                ('custom', 'responses', 'https://api.example.com/custom/v1'),
                ('custom', 'messages', 'https://api.example.com/custom/v1')):
            with self.subTest(provider=provider, api=api):
                manifest = copy.deepcopy(original)
                environment = manifest['environment']
                model = environment['model']
                generation = {'max_output_tokens' if api == 'responses' else 'max_tokens': 4096}
                model.update(provider=provider, api=api, base_url=base, generation=generation)
                model['tier'] = {
                    'level': 'none-available', 'reasoning': {},
                    'spec_sha256': validator.campaign.digest(
                        {'source': environment['tier_source'], 'level': 'none-available',
                         'generation': generation})}
                published = validator.public_model(model)
                self.assertEqual(published['base_url'], base)
                self.assertNotIn('bridge', published)
                environment['model'] = published
                for attempt in validator.ATTEMPTS:
                    directory = self.bundle / attempt
                    validator.write_json(directory / 'environment.json', environment)
                    status = json.loads((directory / 'status.json').read_text())
                    status['model'] = published
                    validator.write_json(directory / 'status.json', status)
                    if status['eligible']:
                        (directory / 'transport.jsonl').write_text(json.dumps(
                            {'event': 'request', 'settings': generation}) + '\n')
                validator.seal(self.bundle, manifest)
                accepted = validator.validate(self.bundle)['environment']['model']
                self.assertEqual((accepted['provider'], accepted['api'], accepted['base_url']),
                                 (provider, api, base))

    def test_custom_provenance_rejects_private_or_credential_urls(self):
        original = json.loads((self.bundle / 'manifest.json').read_text())
        for base in ('https://127.0.0.1/v1', 'https://10.0.0.1/v1', 'https://api.internal/v1',
                     'https://user:password@api.example.com/v1',
                     'https://api.example.com/v1?token=synthetic', 'https://api.example.com/v1#secret'):
            with self.subTest(base=base):
                manifest = copy.deepcopy(original)
                model = manifest['environment']['model']
                model.update(provider='custom', base_url=base)
                with self.assertRaises(ValueError):
                    validator.public_model(model)
                validator.write_json(self.bundle / 'manifest.json', manifest)
                with self.assertRaises(ValueError):
                    validator.validate(self.bundle)

    def test_oauth_provenance_without_private_endpoint(self):
        for provider, api in (("anthropic_oauth", "messages"), ("codex_oauth", "responses"),
                              ("xai_oauth", "responses")):
            with self.subTest(provider=provider):
                manifest = json.loads((self.bundle / "manifest.json").read_text())
                environment = manifest["environment"]
                model = environment["model"]
                model.update(provider=provider, api=api, base_url="http://127.0.0.1:8765/v1")
                if api == "responses":
                    reasoning_level = "xhigh"
                    model["generation"] = {"max_output_tokens": 32768,
                                            "reasoning": {"effort": reasoning_level}}
                    model["tier"].update(level=reasoning_level,
                                          reasoning={"reasoning": {"effort": reasoning_level}})
                model['tier']['spec_sha256'] = validator.campaign.digest(
                    {'source': environment['tier_source'], 'level': model['tier']['level'],
                     'generation': model['generation']})
                published = validator.public_model(model, 'a' * 64)
                self.assertNotIn('base_url', published)
                self.assertEqual(published['bridge'], {'transport': 'loopback-http', 'binary_sha256': 'a' * 64})
                environment['model'] = published
                for attempt in validator.ATTEMPTS:
                    directory = self.bundle / attempt
                    validator.write_json(directory / 'environment.json', environment)
                    status = json.loads((directory / 'status.json').read_text())
                    status['model'] = published
                    validator.write_json(directory / 'status.json', status)
                    if status['eligible']:
                        (directory / 'transport.jsonl').write_text(json.dumps(
                            {'event': 'request', 'settings': model['tier']['reasoning']}) + '\n')
                validator.seal(self.bundle, manifest)
                self.assertEqual(validator.validate(self.bundle)['environment']['model']['provider'], provider)
                environment['model']['bridge']['binary_sha256'] = 'not-a-digest'
                validator.seal(self.bundle, manifest)
                with self.assertRaises(ValueError):
                    validator.validate(self.bundle)

    def test_devin_provenance_without_private_endpoint(self):
        manifest = json.loads((self.bundle / 'manifest.json').read_text())
        environment = manifest['environment']
        model = environment['model']
        generation = {'max_completion_tokens': 64000, 'reasoning_effort': 'max'}
        model.update(provider='devin', api='chat', base_url='http://127.0.0.1:8417/v1',
                     generation=generation)
        model['tier'] = {'level': 'max', 'reasoning': {'reasoning_effort': 'max'},
                         'spec_sha256': validator.campaign.digest(
                             {'source': environment['tier_source'], 'level': 'max',
                              'generation': generation})}
        published = validator.public_model(model, 'b' * 64)
        self.assertNotIn('base_url', published)
        self.assertEqual(published['bridge'], {'transport': 'loopback-http', 'binary_sha256': 'b' * 64})
        environment['model'] = published
        for attempt in validator.ATTEMPTS:
            directory = self.bundle / attempt
            validator.write_json(directory / 'environment.json', environment)
            status = json.loads((directory / 'status.json').read_text())
            status['model'] = published
            validator.write_json(directory / 'status.json', status)
            if status['eligible']:
                (directory / 'transport.jsonl').write_text(json.dumps(
                    {'event': 'request', 'settings': {'reasoning_effort': 'max'}}) + '\n')
        validator.seal(self.bundle, manifest)
        accepted = validator.validate(self.bundle)['environment']['model']
        self.assertEqual(accepted['provider'], 'devin')
        self.assertNotIn('base_url', accepted)
        environment['model']['bridge']['binary_sha256'] = 'not-a-digest'
        validator.seal(self.bundle, manifest)
        with self.assertRaises(ValueError):
            validator.validate(self.bundle)

    def test_controller_configuration_is_rejected(self):
        self.mutate_json('attempt-1/trajectory.json', lambda t: t.update(config={'controller': 'private'}))
        with self.assertRaisesRegex(ValueError, 'controller configuration'):
            validator.validate(self.bundle)

    def test_size_limit(self):
        with (self.bundle / 'attempt-1/tune.xm').open('r+b') as stream:
            stream.truncate(validator.LIMITS['artifact_bytes'] + 1)
        with self.assertRaisesRegex(ValueError, 'size limit'):
            validator.validate(self.bundle)

    def test_cli_without_credentials(self):
        environment = {key: value for key, value in os.environ.items()
                       if not any(word in key for word in ('KEY', 'TOKEN', 'SECRET'))}
        command = [sys.executable, str(CONTRIB / 'validate_bundle.py'), str(self.bundle)]
        completed = subprocess.run(command, capture_output=True, text=True, env=environment)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        (self.bundle / 'attempt-1/transport.jsonl').write_text('sk-' + 'FAKEONLY' * 4)
        self.reseal()
        completed = subprocess.run(command, capture_output=True, text=True, env=environment)
        self.assertEqual(completed.returncode, 1)
        self.assertNotIn('FAKEONLY', completed.stderr)


if __name__ == '__main__':
    unittest.main()
