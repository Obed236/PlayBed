"""Test helper for a real first-entry nickname choice, not an auth bypass."""
from urllib.parse import parse_qs, urlsplit


def guest_prompt(test, client, path):
    """An actual playable GET opens the explicit guest choice, not a game."""
    first = client.get(path)
    test.assertEqual(first.status_code, 302, path)
    destination = urlsplit(first.location)
    test.assertEqual((destination.scheme, destination.netloc, destination.path), ('', '', '/compte/invite'))
    test.assertEqual(parse_qs(destination.query).get('next'), [path])
    test.assertIn('no-store', first.headers['Cache-Control'])
    choice = client.get(first.location)
    test.assertEqual(choice.status_code, 200)
    test.assertIn('no-store', choice.headers['Cache-Control'])
    test.assertNotIn('recent-games.js', choice.text)
    test.assertIn('name="pseudo"', choice.text)
    test.assertIn('Jouer en invité', choice.text)
    with client.session_transaction() as state:
        test.assertNotIn('guest_token', state)
        test.assertNotIn('handle', state)
        test.assertIn('social_token', state)
    return choice


def enter_chosen_guest(test, client, path, pseudo):
    """Follow production GET/POST/redirect; identity exists only after valid choice."""
    guest_prompt(test, client, path)
    with client.session_transaction() as state:
        token = state['social_token']
    selected = client.post('/compte/invite', data={'token': token, 'pseudo': pseudo, 'next': path})
    test.assertEqual(selected.status_code, 302, selected.text[:200])
    test.assertEqual(selected.location, path)
    with client.session_transaction() as state:
        test.assertIn('guest_token', state)
        test.assertNotIn('handle', state)
    return client.get(selected.location, follow_redirects=True)
