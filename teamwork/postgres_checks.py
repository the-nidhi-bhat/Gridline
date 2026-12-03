from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from hashlib import sha256
from threading import Barrier
from unittest import skipUnless
from django.contrib.auth.models import User
from django.db import connection, connections
from django.test import Client, TransactionTestCase
from django.utils import timezone
from .models import Invite, Membership, Workspace


@skipUnless(connection.vendor == "postgresql", "PostgreSQL row locking")
class ConcurrentInviteTests(TransactionTestCase):
    def test_same_invitation_is_consumed_once(self):
        owner = User.objects.create_user("owner")
        recipient = User.objects.create_user("recipient")
        ws = Workspace.objects.create(name="Team", owner=owner)
        Invite.objects.create(workspace=ws,recipient=recipient,digest=sha256(b"fixture-token").hexdigest(),expires=timezone.now()+timedelta(hours=1))
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(recipient)
        start = Barrier(2)

        def redeem(client):
            try:
                start.wait(timeout=10)
                return client.post("/workspace/", {"action":"join","token":"fixture-token"}).status_code
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = sorted(pool.map(redeem, clients))
        self.assertEqual(statuses, [302,404])
        self.assertEqual(Membership.objects.filter(workspace=ws,user=recipient).count(),1)
