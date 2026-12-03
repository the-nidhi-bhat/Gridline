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
            token = post(owner,'invite',recipient=f'user{clients.index(client)}').context['token']
            self.assertEqual(post(outsider,'join',token=token).status_code,404)
            self.assertEqual(post(client,'join',token=token).status_code,302)
            self.assertEqual(post(outsider,'join',token=token).status_code,404)
        lead_id = int(lead.session["_auth_user_id"])
        member_id = int(member.session["_auth_user_id"])
        for uid in (member_id,int(peer.session["_auth_user_id"])):
            post(owner,'delegate',member=uid,lead=lead_id)
            post(lead,'assign',member=uid,title=f'Item {uid}',criteria='Meet spec',due='2027-01-01')
        task = Task.objects.get(owner_id=member_id)
        self.assertNotContains(peer.get('/workspace/'),f'Item {member_id}')
        self.assertNotContains(outsider.get('/workspace/'),f'Item {member_id}')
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
        self.assertTrue(Notice.objects.filter(user_id=member_id,message__contains='Done').exists())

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
        self.client.post("/workspace/",{"action":"invite","recipient":b.username})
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
    def test_session_revocation_is_scoped(self):
        from .models import AccountSession
        user = User.objects.create_user("member")
        other = User.objects.create_user("stranger")
        device = Client()
        device.force_login(user)
        device_record = AccountSession.objects.get(user=user)
        self.client.force_login(other)
        response = self.client.post("/account/",{"action":"revoke_session","record":device_record.pk})
        self.assertEqual(response.status_code,404)
        self.client.force_login(user)
        self.client.post("/account/",{"action":"revoke_session","record":device_record.pk})
        self.assertEqual(device.get("/account/").status_code,302)
        self.assertEqual(self.client.get("/account/").status_code,200)

    def test_removed_member_loses_access_with_active_session(self):
        from .models import Membership, AccessEvent
        owner = User.objects.create_user("lead")
        member = User.objects.create_user("member")
        ws = Workspace.objects.create(name="Restricted",owner=owner)
        for u in [owner,member]:
            Membership.objects.create(workspace=ws,user=u)
        self.client.force_login(owner)
        other = Client()
        other.force_login(member)
        self.client.post("/workspace/",{"action":"remove","member":member.pk,"confirmation":"member"})
        self.assertNotContains(other.get("/workspace/"),"Restricted")
        self.assertEqual(other.post("/workspace/",{"action":"assign"}).status_code,403)
        self.assertTrue(AccessEvent.objects.filter(workspace=ws,subject=member,action="Member removed").exists())
from django.test import override_settings

@override_settings(MAIL_ENABLED=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",DEFAULT_FROM_EMAIL="test@example.invalid")
class EmailSecurityTests(TestCase):
    def test_confirm_and_recover(self):
        from django.core import mail
        from urllib.parse import urlsplit
        from .models import RecoveryAddress
        user = User.objects.create_user("reset-member",password="Original-secure-492")
        self.client.force_login(user)
        form = {"email":"test@example.invalid","password":"Original-secure-492"}
        self.assertEqual(self.client.post("/auth/verify/",form).status_code,200)
        link = urlsplit(mail.outbox[-1].body.splitlines()[-1]).path
        self.client.get(link)
        self.assertFalse(RecoveryAddress.objects.exists())
        self.client.post(link)
        self.assertEqual(RecoveryAddress.objects.get().user,user)
        self.assertEqual(self.client.post(link).status_code,400)
        self.client.logout()
        self.client.post("/auth/recover/",{"email":form["email"]})
        reset = urlsplit(mail.outbox[-1].body.splitlines()[-1]).path
        clean = self.client.get(reset).url
        response = self.client.post(clean,{"new_password1":"Updated-secure-839","new_password2":"Updated-secure-839"})
        self.assertEqual(response.status_code,302)
        user.refresh_from_db()
        self.assertTrue(user.check_password("Updated-secure-839"))
        self.assertNotEqual(self.client.get(reset).status_code,302)
class RoleTests(TestCase):
    def test_role_boundaries(self):
        from .models import Membership
        owner, member, admin = [User.objects.create_user(name) for name in ("director","reader","manager")]
        ws = Workspace.objects.create(name="Company",owner=owner)
        for u,role in [(owner,"member"),(member,"viewer"),(admin,"admin")]:
            Membership.objects.create(user=u,workspace=ws,role=role)
        task = Task.objects.create(workspace=ws,owner=member,reviewer=owner,due="2027-01-01",title="View only")
        self.client.force_login(member)
        for role in ("viewer","guest"):
            Membership.objects.filter(user=member).update(role=role)
            self.assertContains(self.client.get("/workspace/"),"View only")
            self.assertEqual(self.client.post("/workspace/",{"action":"progress","task":task.pk,"status":"Stuck"}).status_code,403)
        self.client.force_login(admin)
        self.assertEqual(self.client.post("/workspace/",{"action":"transfer","member":admin.pk,"confirmation":ws.name}).status_code,403)
        self.assertEqual(self.client.post("/workspace/",{"action":"role","member":member.pk,"role":"admin"}).status_code,403)
        self.client.force_login(owner)
        self.assertEqual(self.client.post("/workspace/",{"action":"role","member":member.pk,"role":"member"}).status_code,302)
        self.assertEqual(Membership.objects.get(user=member).role,"member")
    def test_close_preserves_workspace_owner_and_shared_history(self):
        from .models import PersonalTask
        owner = User.objects.create_user("owner",password="Example-original-781")
        member = User.objects.create_user("participant",password="Example-original-781")
        ws = Workspace.objects.create(name="Team",owner=owner)
        form = {"action":"close_account","current_password":"Example-original-781","confirm_username":"owner"}
        self.client.force_login(owner)
        self.assertEqual(self.client.post("/account/",form).status_code,409)
        self.client.force_login(member)
        task = Task.objects.create(workspace=ws,owner=member,reviewer=owner,title="Shared",due="2027-01-01")
        PersonalTask.objects.create(owner=member,title="Private")
        form["confirm_username"]="participant"
        self.assertEqual(self.client.post("/account/",form).status_code,302)
        member.refresh_from_db()
        self.assertFalse(member.is_active)
        self.assertFalse(member.has_usable_password())
        self.assertFalse(PersonalTask.objects.filter(owner=member).exists())
        self.assertTrue(Task.objects.filter(pk=task.pk).exists())
class AuthenticatorTests(TestCase):
    def test_second_factor_protects_existing_sessions(self):
        import pyotp
        from .models import Authenticator
        user = User.objects.create_user("tester",password="Example-original-781")
        device = Client()
        device.force_login(user)
        self.client.force_login(user)
        setup = self.client.post("/auth/enroll/",{"password":"Example-original-781"})
        seed = setup.context["seed"]
        code = pyotp.TOTP(seed).now()
        enrolled = self.client.post("/auth/enroll/",{"code":code})
        recovery = enrolled.context["recovery"]
        self.assertNotIn(seed.encode(), bytes(Authenticator.objects.get(user=user).ciphertext))
        self.assertRedirects(device.get("/account/"),"/auth/challenge/",fetch_redirect_response=False)
        self.assertRedirects(device.post("/workspace/",{"action":"create","name":"Denied"}),"/auth/challenge/",fetch_redirect_response=False)
        self.assertFalse(Workspace.objects.filter(name="Denied").exists())
        self.assertContains(device.post("/auth/challenge/",{"code":code}),"already used")
        self.assertRedirects(device.post("/auth/challenge/",{"code":recovery}),"/auth/enroll/")
        self.assertEqual(device.get("/account/").status_code,200)
        device.logout()
        device.force_login(user)
        self.assertContains(device.post("/auth/challenge/",{"code":recovery}),"already used")
class PlanningTests(TestCase):
    def test_portfolio_assignment_comment_and_my_work_scope(self):
        from .models import Membership, Project, Milestone, Comment
        owner, member, outsider = [User.objects.create_user(n) for n in ("director","member","other")]
        ws = Workspace.objects.create(name="Design",owner=owner)
        foreign = Workspace.objects.create(name="Other",owner=outsider)
        Membership.objects.create(workspace=foreign,user=outsider)
        for u in (owner,member):
            Membership.objects.create(workspace=ws,user=u)
        self.client.force_login(owner)
        def act(action,**data):
            return self.client.post("/workspace/",{"action":action,**data})
        act("project",name="Launch portfolio")
        project=Project.objects.get(workspace=ws)
        act("milestone",project=project.pk,title="Ready",due="2027-02-01")
        milestone=Milestone.objects.get(project=project)
        act("assign",member=member.pk,title="Check artwork",criteria="Approved",due="2027-01-20",milestone=milestone.pk)
        task=Task.objects.get(milestone=milestone)
        self.client.force_login(member)
        self.assertEqual(act("comment",task=task.pk,body="Artwork ready").status_code,302)
        self.assertContains(self.client.get("/my-work/"),task.title)
        self.client.force_login(outsider)
        self.assertNotContains(self.client.get("/my-work/"),task.title)
        self.assertEqual(act("comment",task=task.pk,body="Wrong workspace").status_code,404)
        self.assertEqual(Comment.objects.filter(task=task).count(),1)
    def test_dependencies_block_cycles_and_premature_approval(self):
        from .models import Membership, TaskDependency
        lead = User.objects.create_user("teamlead")
        member = User.objects.create_user("designer")
        ws = Workspace.objects.create(name="Launch", owner=lead)
        for u in (lead,member):
            Membership.objects.create(workspace=ws,user=u)
        parent, child = [Task.objects.create(title=t,owner=member,reviewer=lead,due="2027-01-01",workspace=ws) for t in ("First","Second")]
        self.client.force_login(lead)
        def send(action,**data):
            return self.client.post("/workspace/",{"action":action,**data})
        send("dependency",task=child.pk,prerequisite=parent.pk)
        self.assertContains(send("dependency",task=parent.pk,prerequisite=child.pk),"Dependency cycle")
        self.assertEqual(TaskDependency.objects.count(),1)
        child.status="In review"
        child.save()
        submission=Submission.objects.create(task=child,evidence="Ready")
        self.assertContains(send("approve",task=child.pk,submission=submission.pk,feedback="Checked"),"Complete prerequisites")
        child.refresh_from_db()
        self.assertEqual(child.status,"In review")
    def test_filter_and_capacity_privacy(self):
        from .models import Membership, SavedFilter
        lead,member = [User.objects.create_user(n) for n in ("lead","person")]
        ws=Workspace.objects.create(owner=lead,name="Planning")
        for u in (lead,member):
            Membership.objects.create(user=u,workspace=ws)
        self.client.force_login(member)
        self.client.post("/workspace/",{"action":"capacity","capacity":"12"})
        self.client.post("/workspace/",{"action":"filter","name":"Mine","status":"Stuck","query":"Q4"})
        saved=SavedFilter.objects.get()
        self.assertEqual(Membership.objects.get(user=member).weekly_capacity,12)
        self.client.force_login(lead)
        self.assertEqual(self.client.get("/workspace/",{"filter":saved.pk}).status_code,404)
