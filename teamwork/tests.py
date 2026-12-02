from django.test import TestCase, Client
from .models import Invite, Notice, Submission, Task, Workspace


class CollaborationTest(TestCase):
    def test_independent_users_and_review(self):
        clients = [Client() for _ in range(5)]
        owner, lead, member, peer, outsider = clients
        def post(client, action, **fields):
            return client.post('/workspace/', {'action':action,**fields})
        for index, client in enumerate(clients):
            self.assertEqual(post(client,'register',username=f'user{index}',password='Sample-passphrase-4317').status_code,302)
        post(owner,'create',name='Launch')
        for client in (lead,member,peer):
            token = post(owner,'invite').context['token']
            self.assertEqual(post(client,'join',token=token).status_code,302)
            self.assertEqual(post(outsider,'join',token=token).status_code,404)
        for uid in (3,4):
            post(owner,'delegate',member=uid,lead=2)
            post(lead,'assign',member=uid,title=f'Item {uid}',criteria='Meet spec',due='2027-01-01')
        task = Task.objects.get(owner_id=3)
        self.assertNotContains(peer.get('/workspace/'),'Item 3')
        self.assertNotContains(outsider.get('/workspace/'),'Item 3')
        self.assertEqual(post(lead,'invite').status_code,403)
        post(member,'progress',task=task.pk,status='Done')
        task.refresh_from_db()
        self.assertEqual(task.status,'Not started')
        post(member,'submit',task=task.pk,evidence='Draft')
        first = Submission.objects.get(task=task)
        post(lead,'changes',task=task.pk,submission=first.pk,feedback='Revise')
        post(member,'submit',task=task.pk,evidence='Final')
        post(lead,'approve',task=task.pk,submission=first.pk,feedback='Stale')
        task.refresh_from_db()
        self.assertEqual(task.status,'In review')
        post(lead,'approve',task=task.pk,submission=task.submission_set.last().pk,feedback='Accepted')
        task.refresh_from_db()
        self.assertEqual(task.status,'Done')
        self.assertContains(member.get('/workspace/'),'Accepted')
        self.assertEqual(task.submission_set.count(),2)
        self.assertTrue(Notice.objects.filter(user_id=3,message__contains='Done').exists())

