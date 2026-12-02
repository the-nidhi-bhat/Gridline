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

from django.contrib.auth.models import User
from django.test import TestCase
from .models import Profile


class AccountTests(TestCase):
    def test_private_profile_and_password_rotation(self):
        user = User.objects.create_user("member", password="Example-first-743")
        self.client.force_login(user)
        from django.test import Client
        other = Client()
        other.force_login(user)
        response = self.client.post("/account/", {"name":"Sam", "designation":"Lead", "timezone":"Asia/Kolkata","bio":"Organizer"})
        self.assertEqual(response.status_code,302)
        self.assertEqual(Profile.objects.get(user=user).designation,"Lead")
        response = self.client.post("/account/", {"action":"password","old_password":"Example-first-743","new_password1":"Example-rotated-921","new_password2":"Example-rotated-921"})
        self.assertEqual(response.status_code,302)
        self.assertEqual(self.client.get("/account/").status_code,200)
        self.assertEqual(other.get("/account/").status_code,302)

    def test_login_throttle(self):
        from django.utils import timezone
        from django.utils.crypto import salted_hmac
        from .models import AuthWindow
        key = salted_hmac("gridline-auth", "127.0.0.1", algorithm="sha256").hexdigest()
        AuthWindow.objects.create(key=key, started=timezone.now(),attempts=30)
        self.assertEqual(self.client.post("/workspace/",{"action":"login"}).status_code,429)

    def test_google_requires_configuration(self):
        from django.test import override_settings
        with override_settings(GOOGLE_ENABLED=False):
            self.assertEqual(self.client.post("/auth/google/").status_code,404)
            self.assertNotContains(self.client.get("/workspace/"),"Continue with Google")
    def test_digest_retries_and_personal_scope(self):
        from datetime import date
        from .digest import emit_overdue
        from .models import PersonalTask
        owner = User.objects.create_user("organizer")
        member = User.objects.create_user("assignee")
        ws = Workspace.objects.create(owner=owner,name="Private")
        Task.objects.create(workspace=ws,title="Overdue",reviewer=owner,owner=member,due=date(2026,1,1))
        self.assertEqual(emit_overdue(date(2026,2,1)),1)
        self.assertEqual(emit_overdue(date(2026,2,1)),0)
        self.assertEqual(self.client.get("/jobs/overdue/").status_code,403)
        personal = PersonalTask.objects.create(owner=member,title="Personal only")
        self.client.force_login(owner)
        self.assertNotContains(self.client.get("/account/"),"Personal only")
        self.assertEqual(self.client.post("/account/",{"action":"personal_done","task":personal.pk}).status_code,404)
    def test_revoke_transfer_and_export(self):
        from .models import Membership, PersonalTask
        a = User.objects.create_user("first")
        b = User.objects.create_user("next")
        ws = Workspace.objects.create(name="Team",owner=a)
        for user in [a,b]:
            Membership.objects.create(workspace=ws,user=user)
        self.client.force_login(a)
        self.client.post("/workspace/",{"action":"invite"})
        invite = Invite.objects.get()
        self.client.post("/workspace/",{"action":"revoke","invite":invite.pk})
        invite.refresh_from_db()
        self.assertTrue(invite.used)
        self.client.post("/workspace/",{"action":"transfer","member":b.pk,"confirmation":"Team"})
        ws.refresh_from_db()
        self.assertEqual(ws.owner,b)
        self.assertEqual(self.client.post("/workspace/",{"action":"invite"}).status_code,403)
        PersonalTask.objects.create(owner=b,title="Only B")
        PersonalTask.objects.create(owner=a,title="Only A")
        exported = self.client.post("/account/",{"action":"export"}).json()
        self.assertEqual(exported["personal_tasks"],[{"title":"Only A","done":False}])
