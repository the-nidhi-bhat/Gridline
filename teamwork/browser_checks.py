from django.test import LiveServerTestCase
from playwright.sync_api import sync_playwright, expect


class BrowserWorkflow(LiveServerTestCase):
    def test_five_independent_contexts(self):
        with sync_playwright() as runner:
            browser = runner.chromium.launch(channel='msedge', headless=True)
            pages = []
            for idx in range(5):
                context = browser.new_context(viewport={'width':390 if idx==2 else 1280,'height':900})
                page = context.new_page()
                page.goto(self.live_server_url + '/workspace/')
                page.get_by_label('Username',exact=True).fill('tester'+str(idx))
                page.get_by_label('Password',exact=True).fill('Long-password-4317')
                page.get_by_role('button',name='Create account').click()
                pages.append(page)
            owner,lead,member,peer,outsider = pages
            owner.get_by_label('Workspace name').fill('Launch team')
            owner.get_by_role('button',name='Create workspace').click()
            for page in [lead,member,peer]:
                owner.get_by_label('Recipient username').fill('tester'+str(pages.index(page)))
                owner.get_by_role('button',name='Create single-use invitation').click()
                page.get_by_label('Invitation token').fill(owner.locator('code').inner_text())
                page.get_by_role('button',name='Join',exact=True).click()
            owner.goto(self.live_server_url+'/workspace/')
            for idx in [2,3]:
                owner.get_by_label('Member',exact=True).select_option(label='tester'+str(idx))
                owner.get_by_label('Lead',exact=True).select_option(label='tester1')
                owner.get_by_role('button',name='Assign lead').click()
                lead.reload()
                lead.get_by_label('Item',exact=True).fill('Launch item '+str(idx))
                lead.get_by_label('Acceptance criteria').fill('Reviewed copy')
                lead.get_by_label('Owner',exact=True).select_option(label='tester'+str(idx))
                lead.get_by_label('Due date').fill('2027-01-01')
                lead.get_by_role('button',name='Assign task').click()
            peer.reload()
            peer.get_by_label('Progress',exact=True).select_option('Stuck')
            peer.get_by_role('button',name='Update progress').click()
            member.reload()
            for action in ['Request changes','Approve']:
                member.get_by_label('Evidence').fill('Version for '+action)
                member.get_by_role('button',name='Submit for review').click()
                lead.reload()
                lead.get_by_label('Review feedback').fill('Feedback for '+action)
                lead.get_by_role('button',name=action,exact=True).click()
                member.reload()
            expect(member.locator('article .pill')).to_have_text('Done')
            expect(peer.locator('article .pill')).to_have_text('Stuck')
            expect(outsider.get_by_text('Launch item 2')).to_have_count(0)
            for view in ['Kanban','Calendar','Timeline','Table']:
                member.get_by_role('button',name=view,exact=True).click()
                expect(member.locator('#records')).to_contain_text('Launch item 2')
            page=outsider
            page.goto(self.live_server_url+'/')
            expect(page.locator('#count')).to_contain_text('18 tasks')
            page.get_by_role('button',name='Kanban',exact=True).click()
            expect(page.locator('.lane')).to_have_count(5)
            browser.close()

