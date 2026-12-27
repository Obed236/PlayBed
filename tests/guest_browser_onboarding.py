"""Shared browser QA helpers: explicit, CSRF-protected guest pseudo entry.

Only test code. APIRequestContext shares the browser context's real cookies;
no session injection or compatibility fixture is used here.
"""
from hashlib import sha256
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect


def assert_gate_url(location, destination, base=None):
    parts = urlsplit(location)
    if base is None:
        assert not parts.scheme and not parts.netloc, location
    else:
        origin = urlsplit(base)
        assert (parts.scheme, parts.netloc) == (origin.scheme, origin.netloc), location
    assert parts.path == '/compte/invite' and not parts.fragment, location
    assert parse_qs(parts.query).get('next') == [destination], location


class GuestForm(HTMLParser):
    """Extract the literal fields of the actual server-rendered guest POST."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.active = False
        self.forms = 0
        self.inputs = {}

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'form':
            self.active = attrs.get('action') == '/compte/invite' and attrs.get('method', '').lower() == 'post'
            if self.active:
                self.forms += 1
        elif self.active and tag == 'input' and attrs.get('name'):
            name = attrs['name']
            assert name not in self.inputs, name
            self.inputs[name] = attrs

    def handle_endtag(self, tag):
        if tag == 'form':
            self.active = False


def enter_original_as_guest(context, base, route):
    """Verify mandatory alias gate, then submit the real form with a test alias."""
    assert route.startswith(base + '/arcade/originals/') and route.endswith('/')
    destination = route[len(base):]
    gate = context.request.get(route, max_redirects=0)
    assert gate.status == 302, (destination, gate.status)
    location = gate.headers['location']
    assert_gate_url(location, destination)
    onboarding = context.request.get(base + location, max_redirects=0)
    assert onboarding.status == 200 and 'no-store' in onboarding.headers['cache-control']
    form = GuestForm()
    form.feed(onboarding.text())
    assert form.forms == 1 and {'pseudo', 'token', 'next'} <= set(form.inputs), destination
    assert not form.inputs['pseudo'].get('value') and 'required' in form.inputs['pseudo'], destination
    assert form.inputs['next'].get('value') == destination and form.inputs['token'].get('value'), destination
    # Merely visiting the invitation must not mint a playable identity.
    still_blocked = context.request.get(route + 'game.js', max_redirects=0)
    assert still_blocked.status == 302 and still_blocked.headers['location'].startswith('/compte')
    profile = context.request.get(base + '/profil', max_redirects=0)
    assert profile.status == 302 and profile.headers['location'].startswith('/compte')
    alias = 'qa_guest_' + sha256(destination.encode()).hexdigest()[:8]
    response = context.request.post(base + '/compte/invite', form={
        'pseudo': alias, 'token': form.inputs['token']['value'], 'next': destination,
    }, headers={'Origin': base}, max_redirects=0)
    assert response.status == 302 and response.headers['location'] == destination, (destination, response.status)
    # The original private game/asset assertions remain after explicit consent.
    loaded = context.request.get(route, max_redirects=0)
    assert loaded.status == 200 and 'no-store' in loaded.headers['cache-control']
    assert context.request.get(route + 'game.js', max_redirects=0).status == 200
    profile = context.request.get(base + '/profil', max_redirects=0)
    assert profile.status == 200 and 'no-store' in profile.headers['cache-control'] and alias in profile.text()


def choose_guest_on_page(page, base, destination, alias):
    """Use the real mobile-visible form after a catalogue click."""
    page.wait_for_url(lambda url: urlsplit(url).path == '/compte/invite')
    assert_gate_url(page.url, destination, base)
    form = page.locator('form[action="/compte/invite"][method="post"]')
    expect(form).to_have_count(1)
    field = form.locator('input[name="pseudo"]')
    expect(field).to_be_visible()
    expect(field).to_have_value('')
    assert field.get_attribute('required') is not None
    expect(form.locator('input[name="next"]')).to_have_value(destination)
    assert form.locator('input[name="token"]').input_value()
    assert page.request.get(base + '/profil', max_redirects=0).status == 302
    field.fill(alias)
    form.get_by_role('button', name='Jouer en invité', exact=True).click()
