import os
import glob

html_files = glob.glob('c:\\Users\\choub\\Desktop\\AI4SDG3\\securfit_app\\templates\\*.html')

news_link = """<a href="{{ url_for('news') }}" style="font-size: 0.9rem; color: var(--text-main); font-weight: 600;">📰 Actualités</a>
                <div style="width: 1px; height: 16px; background: var(--border); margin: 0 0.5rem;"></div>"""

admin_link = """
                {% if current_user.is_authenticated and current_user.is_admin %}
                <a href="{{ url_for('admin_dashboard') }}" style="background: var(--alert-error, #dc2626); color: #fff; padding: 0.3rem 0.8rem; border-radius: 6px; font-size: 0.8rem; font-weight: 700; text-decoration: none;">⚙️ ADMIN</a>
                {% endif %}"""

for file_path in html_files:
    if 'login.html' in file_path or 'register.html' in file_path or 'admin.html' in file_path or 'news.html' in file_path:
        continue
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        
    if '📰 Actualités' in content: 
        continue
        
    # Inject just after <nav ...>
    nav_start = content.find('<nav style="display: flex; gap: 1rem; align-items: center; overflow-x: auto;">')
    if nav_start != -1:
        insert_idx = nav_start + len('<nav style="display: flex; gap: 1rem; align-items: center; overflow-x: auto;">')
        content = content[:insert_idx] + '\n                ' + news_link + content[insert_idx:]
    
    # Inject just before </nav>
    nav_end = content.find('</nav>')
    if nav_end != -1:
        content = content[:nav_end] + admin_link + '\n            ' + content[nav_end:]
        
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

print("Patching complete.")
