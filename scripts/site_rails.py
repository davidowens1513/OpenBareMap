"""Shared OpenBareMap website header and footer rails."""


def openbaremap_header(current=None):
    links = (
        ('maps', '/maps/', 'All map areas'),
        ('sets', '/sets/', 'Map sets'),
        ('install', '/install/', 'Installation help'),
        (None, 'https://baregps.com/', 'BareGPS apps'),
    )
    nav = ' '.join(
        f'<a href="{href}"{attribute}>{label}</a>'
        for key, href, label in links
        for attribute in (' aria-current="page"' if current == key else '',)
    )
    return (
        '  <a class="skip-link" href="#main">Skip to content</a>\n'
        '  <header class="site-header"><div class="wrap topbar">\n'
        '    <a class="brand" href="/"><img src="/assets/openbaremap.png" width="32" height="32" alt="">OpenBareMap</a>\n'
        f'    <nav aria-label="Main navigation">{nav}</nav>\n'
        '  </div></header>'
    )


def openbaremap_footer(kind='standard'):
    extra = ''
    if kind == 'map':
        extra = ('\n    <nav aria-label="Footer"><a href="https://www.openstreetmap.org/copyright">'
                 'OpenStreetMap data and licence</a></nav>')
    elif kind == 'home':
        extra = ('\n    <nav aria-label="Footer"><a href="https://github.com/davidowens1513/OpenBareMap">'
                 'Project and source</a></nav>')
    return (
        '  <footer class="site-footer"><div class="wrap footer-inner">\n'
        '    <span>© 2026 Apps by Onzy · <a href="mailto:appsbyonzy@gmail.com">'
        'appsbyonzy@gmail.com</a> · <a href="https://appsbyonzy.dev/">appsbyonzy.dev</a></span>'
        f'{extra}\n  </div></footer>'
    )
