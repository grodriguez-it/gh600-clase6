import unittest
from demo import approval_ok, proposal

class Policy(unittest.TestCase):
    def record(self, who='reviewer', state='approved', env='lab-approval'):
        return {'user': {'login': who}, 'state': state, 'environments': [{'name': env}]}
    def test_no_approval(self):
        self.assertFalse(approval_ok([], 'owner', 'repo-owner'))
    def test_non_owner_self_approval(self):
        self.assertFalse(approval_ok([self.record('Owner')], 'owner', 'repo-owner'))
    def test_owner_self_approval(self):
        self.assertTrue(approval_ok([self.record('Owner')], 'owner', 'owner'))
    def test_wrong_env(self):
        self.assertFalse(approval_ok([self.record(env='other')], 'owner', 'repo-owner'))
    def test_independent(self):
        self.assertTrue(approval_ok([self.record()], 'owner', 'repo-owner'))
    def test_rejected(self):
        self.assertFalse(approval_ok([self.record(),self.record(state='rejected')], 'owner', 'repo-owner'))
    def test_proposal(self):
        ctx = {'GITHUB_RUN_ID': '123'}
        self.assertEqual(proposal(ctx)['action'], 'create_one_demo_issue')
