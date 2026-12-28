"""Takes the logo shapes from the Papirus icon theme (GPL-3.0), drops their flat plates and shadows, softens the colours a little,
and saves them as brands.json for icons.py to set on the Sarovar tiles. Only needed when a logo changes."""
import re, json, colorsys, os
P='/usr/share/icons/Papirus/64x64/apps/'
def soft(m):
    r,g,b=(int(m[1][i:i+2],16)/255 for i in (0,2,4)); h,l,s=colorsys.rgb_to_hls(r,g,b)
    if s>.12: s*=.86; l=l*.96+.02
    else: r,g,b=(r*.985,g*.97,b*.93); return '#%02x%02x%02x'%tuple(round(x*255) for x in (r,g,b))
    return '#%02x%02x%02x'%tuple(round(x*255) for x in colorsys.hls_to_rgb(h,l,s))
def shapes(f,plates):
    t=open(P+f+'.svg').read(); t=t[t.index('>',t.index('<svg'))+1:t.rindex('</svg>')]
    t=re.sub(r'<metadata.*?</metadata>|<!--.*?-->','',t,flags=re.S)
    if plates: t=re.sub(r'\s*<(circle|rect)[^>]*(r="28(\.5)?"|width="56")[^>]*/>','',t)
    t=re.sub(r'\s*<(path|circle|rect|ellipse)[^>]*opacity:0?\.[12]\d*[;"][^>]*/>','',t)                  # flat shadows and glints: the tile has its own light
    t=re.sub(r'\s*<g style="opacity:0?\.2".*?</g>','',t,flags=re.S)
    t=re.sub(r'(?<!url\()#([0-9a-fA-F]{6})\b',soft,t); return re.sub(r'\s*\n\s*','',t)
B=dict(firefox=('firefox',0),chrome=('google-chrome',0),chromium=('chromium',0),vscode=('vscode',0),thunderbird=('thunderbird',0),slack=('slack',1),telegram=('telegram',1),discord=('discord',1),postman=('postman',1),zoom=('Zoom',1),
 meet=('google-meet',0),vlc=('vlc',0),gimp=('gimp',0),simplenote=('simplenote',1))
out={k:shapes(*v) for k,v in B.items() if os.path.exists(P+v[0]+'.svg')}
json.dump(out,open(os.path.dirname(os.path.realpath(__file__))+'/brands.json','w'),indent=0); print({k:len(v) for k,v in out.items()}, {k:re.findall(r'id="([^"]+)"',v) for k,v in out.items() if 'id="' in v})
