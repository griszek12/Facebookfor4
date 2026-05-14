from flask import Flask, request, session, redirect, render_template_string
import requests
import re

app = Flask(__name__)
app.secret_key = 'zmien-to-na-losowy-ciag-znakow'

TEMPLATE = '''<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Facebook Proxy</title>
<style>
body { font-family: sans-serif; margin: 0; padding: 0; background: #f0f2f5; font-size: 14px; }
.bar { background: #1877f2; color: white; padding: 8px 12px; display: flex; justify-content: space-between; align-items: center; }
.bar a { color: white; text-decoration: none; font-size: 12px; margin-left: 10px; }
.login-box { max-width: 320px; margin: 40px auto; background: white; padding: 20px; border-radius: 8px; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
.login-box h2 { color: #1877f2; margin-top: 0; }
.login-box input { width: 100%; padding: 8px; margin: 6px 0; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px; font-size: 13px; }
.login-box button { width: 100%; padding: 10px; background: #1877f2; color: white; border: none; border-radius: 4px; font-size: 14px; cursor: pointer; margin-top: 8px; }
.login-box .hint { font-size: 11px; color: #666; margin-top: 12px; line-height: 1.6; }
.content { padding: 8px; }
.error { background: #fee; color: #c00; padding: 10px; border-radius: 4px; margin: 10px; }
</style>
</head>
<body>
<div class="bar">
  <strong>&#128279; Facebook Proxy</strong>
  {% if logged_in %}
  <div>
    <a href="/?p=/messages">Wiadomości</a>
    <a href="/logout">Wyloguj</a>
  </div>
  {% endif %}
</div>

{% if not logged_in %}
<div class="login-box">
  <h2>Zaloguj przez cookies</h2>
  <form method="POST" action="/login">
    <label>c_user:</label>
    <input type="text" name="c_user" placeholder="np. 100082516355196" required>
    <label>xs:</label>
    <input type="text" name="xs" placeholder="np. 26%3AeY4t..." required>
    <button type="submit">Zaloguj</button>
  </form>
  <div class="hint">
    Jak znaleźć cookies:<br>
    1. Wejdź na facebook.com na komputerze<br>
    2. F12 → Dane → Ciasteczka → facebook.com<br>
    3. Skopiuj c_user i xs
  </div>
</div>
{% else %}
<div class="content">
  {% if error %}
  <div class="error">{{ error }}</div>
  {% else %}
  {{ content|safe }}
  {% endif %}
</div>
{% endif %}
</body>
</html>'''

def fetch_facebook(path, c_user, xs):
    url = 'https://mbasic.facebook.com' + path
    headers = {
        'Cookie': f'c_user={c_user}; xs={requests.utils.unquote(xs)}',
        'User-Agent': 'Mozilla/5.0 (compatible; MSIE 6.0; Windows CE)',
        'Accept-Language': 'pl,en',
    }
    try:
        r = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
        return r.text
    except Exception as e:
        return None

def rewrite_links(html):
    # Rewrite href links
    html = re.sub(
        r'href="(?:https?://mbasic\.facebook\.com)?(/[^"]*)"',
        lambda m: f'href="/?p={requests.utils.quote(m.group(1), safe="")}"',
        html
    )
    # Rewrite form actions
    html = re.sub(
        r'action="(?:https?://mbasic\.facebook\.com)?(/[^"]*)"',
        lambda m: f'action="/?p={requests.utils.quote(m.group(1), safe="")}"',
        html
    )
    return html

@app.route('/login', methods=['POST'])
def login():
    session['c_user'] = request.form.get('c_user', '').strip()
    session['xs'] = request.form.get('xs', '').strip()
    return redirect('/?p=/messages')

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/', methods=['GET', 'POST'])
def index():
    logged_in = 'c_user' in session and 'xs' in session
    content = ''
    error = ''

    if logged_in:
        path = request.args.get('p', '/messages')
        if not re.match(r'^/[a-zA-Z0-9/_\-?=&.%]*$', path):
            path = '/messages'

        if request.method == 'POST':
            # Handle form submissions (sending messages)
            form_path = request.args.get('p', '/messages')
            url = 'https://mbasic.facebook.com' + form_path
            headers = {
                'Cookie': f'c_user={session["c_user"]}; xs={requests.utils.unquote(session["xs"])}',
                'User-Agent': 'Mozilla/5.0 (compatible; MSIE 6.0; Windows CE)',
                'Content-Type': 'application/x-www-form-urlencoded',
            }
            try:
                r = requests.post(url, headers=headers, data=request.form, timeout=15, allow_redirects=True)
                html = r.text
            except:
                error = 'Błąd wysyłania wiadomości.'
                html = ''
        else:
            html = fetch_facebook(path, session['c_user'], session['xs'])

        if html is None:
            error = 'Błąd połączenia z Facebookiem. Spróbuj ponownie.'
        else:
            # Extract body
            body_match = re.search(r'<body[^>]*>(.*?)</body>', html, re.DOTALL | re.IGNORECASE)
            content = body_match.group(1) if body_match else html
            # Remove scripts
            content = re.sub(r'<script\b[^>]*>.*?</script>', '', content, flags=re.DOTALL | re.IGNORECASE)
            # Rewrite links
            content = rewrite_links(content)

    return render_template_string(TEMPLATE, logged_in=logged_in, content=content, error=error)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=7860)
