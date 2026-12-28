import os,re,glob,shutil
H=os.path.expanduser('~'); D=H+'/.local/share/icons/Sarovar'
shutil.rmtree(D,ignore_errors=True)
for d in('apps','places','mimetypes'): os.makedirs(f'{D}/scalable/{d}')
os.makedirs(D+'/small/mimetypes')
open(D+'/index.theme','w').write('''[Icon Theme]
Name=Sarovar
Comment=Teal enamel, copper and rose
Inherits=Papirus-Dark,breeze-dark,Adwaita,hicolor
Example=folder
Directories=scalable/apps,scalable/places,scalable/mimetypes,small/mimetypes

[scalable/apps]
Context=Applications
Size=64
MinSize=16
MaxSize=512
Type=Scalable

[scalable/places]
Context=Places
Size=64
MinSize=22
MaxSize=512
Type=Scalable

[scalable/mimetypes]
Context=MimeTypes
Size=64
MinSize=31
MaxSize=512
Type=Scalable

[small/mimetypes]
Context=MimeTypes
Size=22
MinSize=8
MaxSize=30
Type=Scalable
''')
def lg(i,*s,**k): return f'<linearGradient id="{i}" x1="0" y1="0" x2="0" y2="1">'+''.join(f'<stop offset="{o}" stop-color="{c}"/>' for o,c in s)+'</linearGradient>'
DEFS=(lg('teal',(0,'#2b6166'),(1,'#0d2b2e'))+lg('dark',(0,'#1a3436'),(1,'#050f0f'))+lg('rose',(0,'#f9c6c6'),(1,'#b4566a'))+lg('cop',(0,'#f3c39c'),(1,'#a65f38'))
+lg('cream',(0,'#fffaf1'),(1,'#e2cfb9'))+lg('jade',(0,'#a6e3d2'),(1,'#2f676c'))+lg('dusk',(0,'#10363a'),(.6,'#d98b86'),(.62,'#153a3d'),(1,'#081b1c'))
+'<linearGradient id="rim" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".75"/><stop offset=".35" stop-color="#fff" stop-opacity=".08"/><stop offset="1" stop-color="#fff" stop-opacity=".16"/></linearGradient>'
'<radialGradient id="shine" cx=".5" cy="0" r=".75"><stop offset="0" stop-color="#fff" stop-opacity=".3"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
'<filter id="sh" x="-30%" y="-30%" width="160%" height="170%"><feDropShadow dx="0" dy="1.8" stdDeviation="1.5" flood-color="#03181a" flood-opacity=".5"/></filter>')
SQ='M32 3C54 3 61 10 61 32S54 61 32 61 3 54 3 32 10 3 32 3Z'
def tile(bg,g): return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>{DEFS}</defs><path d="{SQ}" fill="url(#{bg})"/><path d="{SQ}" fill="url(#shine)"/><g filter="url(#sh)">{g}</g><path d="{SQ}" fill="none" stroke="url(#rim)" stroke-width="1"/></svg>'
def S(d,c,w=4.5): return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>'
def F(d,c): return f'<path d="{d}" fill="{c}"/>'
C,O,R,J,T='url(#cream)','url(#cop)','url(#rose)','url(#jade)','#19464b'
def page(inner): return F('M19 12h19l9 9v27a4 4 0 0 1-4 4H19a4 4 0 0 1-4-4V16a4 4 0 0 1 4-4z',C)+F('M38 12l9 9h-6a3 3 0 0 1-3-3z','#c9a988')+inner
def ray(n,r0,r1,c,w): 
    import math
    return ''.join(S(f'M{32+r0*math.cos(a):.2f} {32+r0*math.sin(a):.2f}L{32+r1*math.cos(a):.2f} {32+r1*math.sin(a):.2f}',c,w) for a in [2*math.pi*i/n for i in range(n)])
I={
'files':('teal',F('M14 22a4 4 0 0 1 4-4h9l5 5h14a4 4 0 0 1 4 4v6H14z',O)+'<rect x="18" y="24" width="28" height="14" rx="2" fill="#fff6ea"/>'+F('M12.5 30h39a2.5 2.5 0 0 1 2.5 2.9l-2 11.7a4 4 0 0 1-4 3.4H16a4 4 0 0 1-4-3.4l-2-11.7A2.5 2.5 0 0 1 12.5 30z',C)),
'chrome':('rose',f'<circle cx="32" cy="32" r="18.5" fill="{C}"/><circle cx="32" cy="32" r="14.5" fill="none" stroke="#b4566a" stroke-opacity=".35" stroke-width="1.2" stroke-dasharray="1.2 4.49"/>'+F('M42 22L35 35l-6-6z','#b4566a')+F('M22 42l7-13 6 6z','#204f53')+'<circle cx="32" cy="32" r="1.8" fill="#fff"/>'),
'firefox':('cop',f'<circle cx="32" cy="33" r="17.5" fill="{C}"/><circle cx="35" cy="31" r="11.5" fill="#1e4e52"/>'+F('M23.6 38.5C29 45 41 44 45.500 36c-3 2.500-7 3-10.500 1-3.500-2-4.500-5.500-8.500-6.500-2.500-.6-4.500.8-4.700 2.800-.1 1.800.7 3.600 1.800 5.200z',R)+F('M31 13.500c5 .5 8 3.500 9.500 7-3-1.800-6.500-2.200-9.500-1z',C)),
'terminal':('dark',S('M18 23l10 9-10 9',J,5)+f'<rect x="32" y="38.5" width="15" height="5" rx="2.5" fill="{O}"/>'),
'code':('cream',S('M23 21L12.5 32 23 43M41 21l10.500 11L41 43',T,5)+S('M35.500 19l-7 26','#c9736f')),
'music':('cop',F('M26 20.5l20-4.5v23.5a6 5 0 1 1-4-4.7V25l-12 2.7v16.8a6 5 0 1 1-4-4.7z',C)),
'mail':('jade',f'<rect x="12" y="19" width="40" height="27" rx="5" fill="{C}"/>'+F('M13.5 21.5C14.500 20 15.500 19 17 19h30c1.500 0 2.500 1 3.500 2.500L35 34.500a4.700 4.700 0 0 1-6 0z','#fffdf8')+S('M13.500 22L29 34.800a4.700 4.700 0 0 0 6 0L50.500 22','#b99f86',1)+'<circle cx="32" cy="35.5" r="3.6" fill="#c25f6d"/>'),
'photos':('dusk',f'<circle cx="32" cy="29" r="9.5" fill="{C}"/>'+F('M3.300 39.500h57.400c-.9 7.500-2.900 12.800-6.200 16-4 4-11.900 5.500-22.500 5.500S13.500 59.500 9.500 55.500C6.200 52.300 4.200 47 3.300 39.500z','#103235')+S('M22 44h20M25.500 48.500h13M29 53h6','#f6d3bd',2.2)),
'notes':('cream',F('M32 3C52 3 59.500 9 60.700 23H3.300C4.500 9 12 3 32 3z',O)+S('M16 33h32M16 41h32M16 49h19','#5e7e80',3)),
'settings':('dark',f'<circle cx="32" cy="32" r="21" fill="none" stroke="#dca27a" stroke-opacity=".7" stroke-width="3" stroke-dasharray="1.2 4.298"/><circle cx="32" cy="32" r="15.5" fill="{O}"/><circle cx="32" cy="32" r="12" fill="{C}"/>'+S('M32 22.500v7','#a65f38',3.2)),
'slack':('cream',''.join(f'<g transform="rotate({a} 32 32)"><rect x="24.500" y="12.500" width="6.800" height="19" rx="3.400" fill="{c}"/><rect x="33.500" y="12.500" width="6.800" height="7" rx="3.400" fill="{c}"/></g>' for a,c in((0,'#225a5f'),(90,'#d98a57'),(180,'#c25f6d'),(270,'#4a858a')))),
'telegram':('jade',F('M50.500 15.500L11.500 30.500c-1.500.6-1.400 2.600.1 3l9.900 3 4 11.500c.5 1.400 2.300 1.700 3.200.5l5-6 9.800 7.200c1.200.9 2.900.2 3.200-1.300l5.800-31c.2-1.400-.9-2.400-2-1.900z',C)+S('M22 36.500L44 22 29 41v7','#8fae9f',1.8)),
'discord':('teal',F('M20 18.500c8-2.500 16-2.500 24 0 4.500 6.500 7 14 6.500 21.500-3.500 3-7 4.500-10.500 5.500l-2.500-4c-3.500.8-7.500.8-11 0l-2.500 4c-3.500-1-7-2.500-10.500-5.500-.5-7.500 2-15 6.500-21.500z',C)+'<ellipse cx="25" cy="32" rx="3.600" ry="4" fill="#19464b"/><ellipse cx="39" cy="32" rx="3.600" ry="4" fill="#19464b"/>'),
'postman':('cop',f'<circle cx="32" cy="32" r="17.500" fill="{C}"/>'+S('M22 42L42 22M31 22h11v11','#b4566a',4.5)),
'video':('teal',f'<rect x="11" y="21" width="27" height="22" rx="6" fill="{C}"/>'+F('M41 29.500l9.500-6.500c1-.7 2.500 0 2.500 1.300v15.400c0 1.300-1.500 2-2.500 1.300L41 34.500z',O)),
'meet':('jade',f'<rect x="11" y="21" width="27" height="22" rx="6" fill="{C}"/>'+F('M41 29.500l9.500-6.500c1-.7 2.500 0 2.500 1.300v15.400c0 1.300-1.500 2-2.500 1.300L41 34.500z','#c25f6d')),
'tasks':('rose',f'<circle cx="32" cy="32" r="18.500" fill="{C}"/>'+S('M23 32.500l6.500 6.500L42 26','#225a5f',5)),
'player':('rose',f'<circle cx="32" cy="32" r="18.500" fill="{C}"/>'+F('M27 23.500v17c0 1.500 1.600 2.300 2.900 1.500l13-8.500c1.100-.7 1.100-2.300 0-3l-13-8.500c-1.300-.8-2.900 0-2.900 1.500z','#225a5f')),
'paint':('cream',S('M46 15L30 33',O,7)+F('M29.500 31c4 .5 6.500 3 6.500 7-1 8-10 12-21 10 4-2.500 3.500-6 5-10 1.300-4 5-7.500 9.500-7z','#225a5f')),
'writer':('teal',page(S('M22 29h18M22 36h18M22 43h11','#5e7e80',2.8))),
'calc':('jade',page('<path d="M21 27h20v18H21zM21 33h20M21 39h20M28 27v18M34.500 27v18" fill="none" stroke="#225a5f" stroke-width="2"/>')),
'impress':('cop',page('<circle cx="31" cy="36" r="9" fill="#225a5f"/>'+F('M31 36V27a9 9 0 0 1 9 9z','#e59b9f'))),
'draw':('rose',page('<circle cx="27" cy="33" r="6" fill="#d98a57"/><rect x="28" y="35" width="12" height="11" rx="2" fill="#225a5f"/>')),
'math':('dark',page(S('M22 37l3 0 3.500 8L34 28h7','#b4566a',2.8))),
'office':('teal',page(F('M23 29h7v7h-7zM33 29h7v7h-7zM23 39h7v7h-7zM33 39h7v7h-7z','#c98a62'))),
'calculator':('dark',''.join(f'<rect x="{x}" y="{y}" width="14.500" height="14.500" rx="4.500" fill="{c}"/>' for x,y,c in((16,16,C),(33.500,16,C),(16,33.500,C),(33.500,33.500,O)))+S('M23.200 20v6.500M20 23.250h6.500M37.500 23.250h6.500M20.900 38.400l4.700 4.700M25.600 38.400l-4.700 4.700','#19464b',2)+S('M37.700 39h6M37.700 42.800h6','#fff',2)),
'monitor':('dark',S('M11 34h9l5-13 8 24 6-16 3 5h11',J,4.2)),
'store':('rose',F('M17 24h30l2 21a5 5 0 0 1-5 5.500H20a5 5 0 0 1-5-5.500z',C)+S('M25 29v-7a7 7 0 0 1 14 0v7','#225a5f',3.5)),
'editor':('cream',S('M16 47h22','#5e7e80',3)+F('M42.500 14.500l7 7L29 42l-9.500 2.500L22 35z','#225a5f')+F('M42.500 14.500l3-3a3 3 0 0 1 4.200 0l2.800 2.800a3 3 0 0 1 0 4.200l-3 3z','#d98a57')),
'remote':('teal',f'<rect x="11" y="16" width="42" height="27" rx="5" fill="{C}"/>'+S('M26 49h12','#efe2d0',4)+S('M25 25l6 4.500-6 4.500M39 25l-6 4.500 6 4.500'.replace('M39 25l-6 4.500 6 4.500','M34 35h7'),'#225a5f',3)),
'download':('jade',S('M32 14v22M22.500 28L32 37.500 41.500 28',C,5.5)+S('M17 47h30','#efe2d0',5)),
'claude':('cop',ray(12,5,17.5,'#fff6ea',3.6)),
'archive':('cop',f'<rect x="13" y="16" width="38" height="11" rx="3" fill="{C}"/>'+F('M16 29h32v15a4 4 0 0 1-4 4H20a4 4 0 0 1-4-4z',C)+S('M27 35h10','#b4703f',3.5)),
'camera':('dark',F('M14 22h8l3-5h14l3 5h8a4 4 0 0 1 4 4v17a4 4 0 0 1-4 4H14a4 4 0 0 1-4-4V26a4 4 0 0 1 4-4z',C)+'<circle cx="32" cy="34" r="9" fill="#19464b"/><circle cx="32" cy="34" r="5" fill="#dca27a"/>'),
'shot':('jade',S('M16 24v-8h8M40 16h8v8M48 40v8h-8M24 48h-8v-8',C,4.5)+f'<circle cx="32" cy="32" r="7" fill="#c25f6d"/>'),
'calendar':('cream',F('M32 3C52 3 59.500 9 60.700 22H3.300C4.500 9 12 3 32 3z',R)+''.join(f'<circle cx="{x}" cy="{y}" r="3" fill="{"#c25f6d" if (x,y)==(32,43) else "#5e7e80"}"/>' for y in(33,43) for x in(20,32,44))),
'disk':('dark',f'<circle cx="32" cy="32" r="19" fill="{C}"/><circle cx="32" cy="32" r="12.500" fill="none" stroke="#c9a988" stroke-width="1.500"/><circle cx="32" cy="32" r="6" fill="#225a5f"/>'+S('M46 46L36 35',O,3.5)),
'usage':('jade',f'<circle cx="32" cy="32" r="18.500" fill="{C}"/>'+F('M32 32V13.500A18.500 18.500 0 0 1 49.500 38z','#225a5f')+F('M32 32l17.500 6A18.500 18.500 0 0 1 36 50z','#d98a57')),
'help':('teal',S('M24 26a8 8 0 1 1 11.500 7.200c-2.500 1.300-3.500 2.800-3.500 5.300',C,5)+f'<circle cx="32" cy="47" r="3.300" fill="{O}"/>'),
'lock':('dark',S('M23.500 30v-6a8.500 8.500 0 0 1 17 0v6',O,4.5)+f'<rect x="17.500" y="29" width="29" height="20" rx="5" fill="{C}"/><circle cx="32" cy="39" r="3.500" fill="#19464b"/>'),
'fonts':('cream','<path d="M17 47L29.500 17h5L47 47M21.500 37.500h21" fill="none" stroke="#19464b" stroke-width="4.500" stroke-linejoin="round" stroke-linecap="round"/>'),
'backup':('teal',S('M46 24a16.500 16.500 0 1 0 2.500 9',C,4.5)+S('M47.500 14.500V25H37',C,4.5)+S('M32 24v9l6 4',O,3.8)),
'scan':('jade',page(S('M12 34h40','#c25f6d',3.5))),
'pdf':('rose',page(S('M22 30h18M22 37h18M22 44h9','#c98a90',2.8))),
'mic':('rose',f'<rect x="25.500" y="13" width="13" height="23" rx="6.500" fill="{C}"/>'+S('M19 31a13 13 0 0 0 26 0M32 44v6',C,3.8)),
'update':('jade',S('M47 29a15.500 15.500 0 0 0-28-5M17 35a15.500 15.500 0 0 0 28 5',C,5)+S('M18 14.500V25h10M46 49.500V39H36',C,5)),
'package':('cop',F('M32 13l17 8.500-17 8.500-17-8.500z',C)+F('M14 25l16.500 8.200V51L14 42.500z','#f3e4d2')+F('M50 25l-16.500 8.200V51L50 42.500z','#d9c1a8')),
'tweak':('teal',S('M20 15v34M32 15v34M44 15v34','#0c2729',4)+f'<circle cx="20" cy="38" r="5.500" fill="{C}"/><circle cx="32" cy="24" r="5.500" fill="{O}"/><circle cx="44" cy="34" r="5.500" fill="{C}"/>'),
'shield':('teal',F('M32 12l17 6v12c0 10-7 17-17 21-10-4-17-11-17-21V18z',C)+S('M24.500 31.500l5.500 5.500 10-11','#225a5f',4.5)),
'clip':('jade',f'<rect x="16" y="15" width="32" height="36" rx="5" fill="{C}"/><rect x="24" y="11" width="16" height="9" rx="4" fill="{O}"/>'+S('M23 29h18M23 36h18M23 43h10','#5e7e80',2.8)),
'chars':('rose',F('M32 14l5.500 11.500L50 27.500l-9 8.800 2.200 12.700L32 43l-11.200 6 2.200-12.700-9-8.800 12.500-2z',C)),
'user':('teal',f'<circle cx="32" cy="25" r="8.5" fill="{C}"/>'+F('M15.5 48c0-9 7-13 16.5-13s16.5 4 16.5 13c0 1.500-1 2.500-2.500 2.500H18c-1.500 0-2.500-1-2.500-2.500z',C)),
'users':('rose',f'<circle cx="41" cy="25" r="6.500" fill="#225a5f"/>'+F('M35 36c9-2 16 2 16 10 0 1.500-1 2-2 2H35z','#225a5f')+f'<circle cx="26" cy="25" r="8" fill="{C}"/>'+F('M11.500 47c0-8 6-12 14.500-12s14.500 4 14.500 12c0 1.500-1 2.500-2.500 2.500H14c-1.500 0-2.500-1-2.500-2.500z',C)),
'keyboard':('dark',f'<rect x="10" y="20" width="44" height="25" rx="5" fill="{C}"/>'+''.join(f'<rect x="{15+i*7.2:.1f}" y="{y}" width="4.800" height="4.500" rx="1.400" fill="#225a5f"/>' for y in(25,31.500) for i in range(5))+f'<rect x="22" y="38" width="20" height="3.800" rx="1.900" fill="#c98a62"/>'),
'mouse':('jade',f'<rect x="21" y="13" width="22" height="38" rx="11" fill="{C}"/><rect x="30" y="19" width="4" height="9" rx="2" fill="#c25f6d"/>'),
'network':('teal',S('M14 27c10-9 26-9 36 0M20.500 34.500c6.500-6 16.500-6 23 0',C,5)+f'<circle cx="32" cy="44" r="5" fill="#dca27a"/>'),
'bluetooth':('jade',S('M22 24l19 15-9.500 8.500v-31L41 25 22 40',C,4.200)),
'power':('rose',F('M36 11L18 35h12l-3 18 19-25H33.500z',C)),
'panel':('dark',f'<rect x="11" y="15" width="42" height="34" rx="6" fill="{C}"/><path d="M11 21a6 6 0 0 1 6-6h5v34h-5a6 6 0 0 1-6-6z" fill="#225a5f"/>'),
'windows':('teal',f'<rect x="12" y="15" width="29" height="22" rx="4.500" fill="#8fd0c2"/><rect x="22" y="26" width="30" height="23" rx="4.500" fill="{C}"/><path d="M22 32v-1.500a4.500 4.500 0 0 1 4.500-4.500h21a4.500 4.500 0 0 1 4.500 4.500V32z" fill="#d98a57"/>'),
'display':('jade',f'<rect x="10" y="15" width="44" height="28" rx="5" fill="{C}"/><rect x="14" y="19" width="36" height="20" rx="2" fill="#19464b"/>'+S('M25 49.500h14','#efe2d0',4.5)),
'bell':('cop',F('M32 13a12 12 0 0 0-12 12v9l-4 7h32l-4-7v-9a12 12 0 0 0-12-12zM27 44a5 5 0 0 0 10 0z',C)),
'moon':('dark',F('M39 14a19 19 0 1 0 11.500 25A15.500 15.500 0 0 1 39 14z',C)),
'puzzle':('rose',F('M16 24h10a5.500 5.500 0 1 1 11 0h10v10a5.500 5.500 0 1 1 0 11v5H16V40a5.500 5.500 0 1 0 0-11z',C)),
'access':('teal',f'<circle cx="32" cy="17" r="4.800" fill="{C}"/>'+S('M18 26c9 3 19 3 28 0M32 28v9M32 36l-6.500 13M32 36l6.500 13',C,5)),
'hand':('jade',S('M24 34V21M30 32V15M36 32V17M42 35V23',C,5)+F('M21.500 32h23v6c0 7-5 12-11.500 12-5 0-8-2-10.500-6L16 35.500c-1-2 1.500-4 3.500-2.500z',C)),
'info':('teal',f'<circle cx="32" cy="19" r="4" fill="#dca27a"/>'+S('M27 29h5v17M26 46h12',C,5)),
'printer':('dark',f'<rect x="21" y="13" width="22" height="13" rx="2" fill="#f3e4d2"/><rect x="12" y="24" width="40" height="19" rx="5" fill="{C}"/><rect x="20" y="36" width="24" height="15" rx="2.500" fill="#d98a57"/>'),
'tablet':('cream','<rect x="12" y="19" width="33" height="27" rx="5" fill="#225a5f"/>'+S('M50 15L34 36',O,5)),
'speaker':('cop',F('M15 26v12h8l12 10V16L23 26z',C)+S('M41 25c3.500 4 3.500 10 0 14M46.500 19.500c6.500 7 6.500 18 0 25',C,4)),
'startup':('cop',F('M44 12c-10 1-18 8-21 18l-7 3 7 3 5 5 3 7 3-7c10-3 17-11 18-21 .5-6-2-8.500-8-8z',C)+'<circle cx="38" cy="26" r="4.500" fill="#225a5f"/>'+F('M18 41c-4 1-5 5-5 10 5 0 9-1 10-5z','#c25f6d')),
'trash':('teal',F('M19 25h26l-2.300 20a4 4 0 0 1-4 3.500H25.300a4 4 0 0 1-4-3.500z',C)+f'<rect x="15.500" y="18.500" width="33" height="5" rx="2.500" fill="{O}"/>'+S('M28 31l.8 11M36 31l-.8 11','#72898b',2.2)),
'trashfull':('teal',S('M23 17l6-5 5 3 6-3 3 6',C,5)+F('M19 25h26l-2.300 20a4 4 0 0 1-4 3.500H25.300a4 4 0 0 1-4-3.500z',C)+f'<rect x="15.500" y="19.500" width="33" height="5" rx="2.500" fill="{O}"/>'+S('M28 31l.8 11M36 31l-.8 11','#72898b',2.2)),
}
NAMES={
'files':'system-file-manager nemo org.gnome.Nautilus file-manager','chrome':'web-browser internet-web-browser',
'terminal':'org.gnome.Terminal utilities-terminal terminal gnome-terminal xterm','code':'gvim vim','music':'org.gnome.Rhythmbox3 rhythmbox multimedia-audio-player',
'mail':'evolution internet-mail','photos':'org.gnome.Shotwell shotwell org.gnome.eog eog multimedia-photo-viewer cs-backgrounds','notes':'accessories-notes',
'settings':'preferences-desktop preferences-system org.gnome.Settings cinnamon-settings systemsettings',
'tasks':'sarovar-superproductivity','player':'multimedia-video-player','paint':'cs-themes cs-color',
'writer':'libreoffice-writer','calc':'libreoffice-calc','impress':'libreoffice-impress','draw':'libreoffice-draw','math':'libreoffice-math','office':'libreoffice-startcenter libreoffice-main',
'calculator':'org.gnome.Calculator accessories-calculator','monitor':'org.gnome.SystemMonitor utilities-system-monitor org.gnome.PowerStats','store':'org.gnome.Software sarovar-snap-store system-software-install','editor':'org.gnome.TextEditor accessories-text-editor',
'remote':'org.remmina.Remmina','download':'transmission-gtk transmission','claude':'claude-desktop','archive':'org.gnome.FileRoller file-roller','camera':'org.gnome.Snapshot','shot':'org.gnome.Screenshot applets-screenshooter',
'calendar':'office-calendar org.gnome.Calendar','disk':'org.gnome.DiskUtility gnome-disks','usage':'org.gnome.baobab baobab','help':'org.gnome.Yelp help-browser','lock':'org.gnome.seahorse.Application','fonts':'org.gnome.font-viewer cs-fonts',
'backup':'org.gnome.DejaDup cs-date-time','scan':'org.gnome.SimpleScan','pdf':'org.gnome.Papers','mic':'org.gnome.SoundRecorder','update':'system-software-update sarovar-firmware','package':'synaptic software-properties package-x-generic','tweak':'org.gnome.tweaks cs-general cs-default-applications',
'user':'cs-user','users':'system-users','keyboard':'cs-keyboard input-keyboard cinnamon-virtual-keyboard ibus-setup preferences-desktop-keyboard','mouse':'cs-mouse input-mouse','network':'cs-network preferences-system-network network-wired gnome-online-accounts-gtk','bluetooth':'blueman blueman-device cs-bluetooth bluetooth','power':'cs-power preferences-system-power','panel':'cs-panel plank','windows':'cs-windows cs-workspaces cs-overview cs-desktop-effects','display':'cs-display video-display cs-desktop computer cs-screensaver nvidia-settings jockey','bell':'cs-notifications','moon':'cs-nightlight','puzzle':'cs-applets cs-desklets cs-extensions','access':'cs-universal-access preferences-desktop-accessibility','hand':'cs-gestures','info':'cs-details dialog-information','printer':'printer','tablet':'cs-tablet','speaker':'cs-sound','startup':'cs-startup-programs cs-actions','shield':'cs-privacy lightdm-settings sarovar-security','clip':'xfce4-clipman-plugin','chars':'org.gnome.Characters preferences-desktop-locale'}
# well-known apps: their own logo and colours, set on our tiles. Shapes come from Papirus (see brands-make.py).
import json
LOGO=json.load(open(os.path.dirname(os.path.realpath(__file__))+'/brands.json'))
DEFS+=''.join(lg('b'+k,(0,a),(1,b)) for k,a,b in(('sky','#5cb8e6','#1b6c9e'),('indigo','#8790f0','#434ca8'),('orange','#f79a6d','#bf5026'),('blue','#6ea8f5','#2d62b8'),('wblue','#5fa6de','#1b5a94'),('green','#84c06a','#35752f'),('amber','#f0b45a','#b0701c')))
def brand(k,bg,names,z=1,dy=0):
    if k in LOGO: I['b'+k]=(bg,f'<g transform="translate({32-32*z:.2f} {32-32*z+dy:.2f}) scale({z})">{LOGO[k]}</g>'); NAMES['b'+k]=names
brand('firefox','dark','firefox firefox-esr org.mozilla.firefox sarovar-firefox',.8)
brand('chrome','cream','google-chrome google-chrome-stable com.google.Chrome',.74)
brand('chromium','cream','chromium chromium-browser org.chromium.Chromium',.74)
brand('vscode','dark','sarovar-code visual-studio-code code vscode com.visualstudio.code vscodium',.72)
brand('thunderbird','dark','thunderbird org.mozilla.Thunderbird sarovar-thunderbird',.8)
brand('slack','cream','slack com.slack.Slack sarovar-slack',.98,.5)
brand('telegram','bsky','sarovar-telegram telegram telegram-desktop org.telegram.desktop',1.12)
brand('discord','bindigo','sarovar-discord discord com.discordapp.Discord',1.1)
brand('postman','borange','sarovar-postman postman',1.12)
brand('zoom','bblue','Zoom us.zoom.Zoom',1.08)
brand('meet','cream','chrome-kjgfgldnnfoeklkmfkjfagphfepbbdan-Default google-meet',.72)
brand('vlc','cream','vlc org.videolan.VLC',.74)
brand('gimp','cream','gimp org.gimp.GIMP',.76)
brand('simplenote','cream','sarovar-simplenote simplenote com.simplenote.Simplenote',.9)
for k,bg in(('writer','bwblue'),('calc','bgreen'),('impress','borange'),('draw','bamber')): I[k]=(bg,I[k][1])
# games and the last system tools
def dots(ps,r,c): return ''.join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x,y in ps)
def sq(ps,s,c,r=3): return ''.join(f'<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="{r}" fill="{c}"/>' for x,y in ps)
DK,RO,CP='#19464b','#c25f6d','#d98a57'
def word(s,c,z,y=41): return f'<text x="32" y="{y}" font-family="URW Gothic,sans-serif" font-weight="600" font-size="{z}" text-anchor="middle" fill="{c}">{s}</text>'
def more(bg,g,*n): I['x'+n[0]]=(bg,g); NAMES['x'+n[0]]=' '.join(n)
more('cop',sq([(15,15),(34,15),(15,34)],15,C,4)+sq([(34,34)],15,DK,4),'org.gnome.TwentyFortyEight')
more('cream',S('M17 21h4M17 32h4M17 43h4',CP,4.5)+S('M28 21h19M28 32h19M28 43h12',DK,4),'org.gnome.Logs')
more('dark',S('M18 31a14 14 0 0 1 28 0v3M23.500 43c1-3 1-7 1-12a7.500 7.500 0 0 1 15 0c0 6-.500 9-1.500 13M31 47c1.200-5 1.200-10 1.200-16M18.300 38v2',O,3.4),'fingwit')
more('teal',dots([(16,32),(24,32),(32,32),(40,32),(48,32)],3.6,C)+dots([(24,20),(40,44)],3.6,CP)+dots([(40,20),(24,44)],3.6,'#e59b9f'),'org.gnome.five-or-more')
more('cop',f'<rect x="15" y="15" width="15" height="15" rx="3" fill="{C}"/><rect x="34" y="15" width="15" height="34" rx="3" fill="{C}"/><rect x="15" y="34" width="15" height="15" rx="3" fill="{DK}"/>','org.gnome.Klotski')
more('jade',dots([(24,24),(40,40)],7.5,C)+dots([(40,24),(24,40)],7.5,'#0f2a2d'),'org.gnome.Reversi')
more('dark',S('M32 14v6',O,3.5)+f'<circle cx="32" cy="13" r="3" fill="#e59b9f"/><rect x="16" y="20" width="32" height="26" rx="8" fill="{C}"/>'+dots([(25,31),(39,31)],3.6,DK)+S('M26 39h12',RO,3),'org.gnome.Robots')
more('rose',sq([(15,15),(34,15),(15,34)],15,C,3)+S('M37 41.500h9M42.500 37l4.500 4.500-4.500 4.500','#fff6ea',3.2),'org.gnome.Taquin')
more('cream',F('M22 49h20v-4l-3-3c1.500-6 5-10 4-17-1-6-6-10-11-10l-1-4-5 5c-5 3-8 9-8 14l3 3 7-4c1 5-5 9-6 15z',DK)+'<circle cx="30" cy="23" r="1.900" fill="#f3e4d2"/>','org.gnome.Chess')
more('dark',F('M36 11L18 35h12l-3 18 19-25H33.500z',O),'cs-thunderbolt')
more('teal',dots([(22,22),(32,32),(42,42),(32,22)],5,C)+dots([(22,32),(22,42),(32,42)],5,'#e59b9f'),'org.gnome.Four-in-a-row')
more('jade',dots([(22,26),(32,20),(42,26)],6,C)+dots([(26,40),(40,40)],7,CP),'org.gnome.SwellFoop')
more('rose',sq([(16,33),(27,33),(38,33),(27,22)],10,C,2.5),'org.gnome.Quadrapassel')
more('dark',S('M32 15v34M15 32h34M20 20l24 24M44 20L20 44',C,3.4)+f'<circle cx="32" cy="32" r="11" fill="{C}"/><circle cx="28.500" cy="28.500" r="3" fill="{RO}"/>','org.gnome.Mines')
more('cream',S('M26 15v34M38 15v34M15 26h34M15 38h34','#5e7e80',2.2)+f'<rect x="15" y="15" width="34" height="34" rx="4" fill="none" stroke="{DK}" stroke-width="3"/>'+word('9',RO,13,36.5),'org.gnome.Sudoku')
more('jade',S('M16 42h10a6 6 0 0 0 6-6v-6a6 6 0 0 1 6-6h8',C,7)+f'<circle cx="45" cy="24" r="1.800" fill="{DK}"/>'+dots([(20,24)],4,RO),'org.gnome.Nibbles')
more('cream',sq([(15,15),(34,34)],15,DK,3)+word('3',CP,16,28).replace('x="32"','x="41.500"')+word('7',CP,16,47).replace('x="32"','x="22.500"'),'org.gnome.Hitori')
more('dark',F('M32 13a13 13 0 0 0-7.500 23.600V41h15v-4.400A13 13 0 0 0 32 13z',O)+S('M27 46h10M29.500 51h5',C,3),'org.gnome.LightsOff')
more('teal',F('M15 15h34L32 32z',C)+F('M49 15v34L32 32z','#e59b9f')+F('M15 49h34L32 32z','#f0c4a3')+F('M15 15v34l17-17z','#a6e3d2'),'org.gnome.Tetravex')
more('rose',f'<rect x="19" y="13" width="26" height="38" rx="5" fill="{C}"/>'+dots([(32,24)],5,DK)+S('M32 45V32M32 39l-6-4M32 39l6-4',RO,2.8),'org.gnome.Mahjongg')
more('dark',S('M14 34h7l5-14 7 26 6-18 3 6h8',R,3.6)+dots([(26,20)],3.400,C),'org.gnome.Sysprof')
more('jade',f'<g transform="rotate(-11 32 32)"><rect x="15" y="16" width="22" height="31" rx="4" fill="#f3e4d2"/></g><rect x="26" y="17" width="23" height="32" rx="4" fill="{C}"/>'+F('M37.500 26c4 4 7.500 6.500 7.500 9.500 0 2.800-3.500 4-5.800 1.800l1 4.700h-5.400l1-4.700c-2.300 2.200-5.800 1-5.800-1.800 0-3 3.500-5.500 7.500-9.500z',DK),'gnome-aisleriot')
more('cop',f'<rect x="16" y="16" width="32" height="32" rx="7" fill="{C}"/>'+dots([(24,24),(40,24),(32,32),(24,40),(40,40)],3.4,RO),'org.gnome.Tali')
for k,(bg,g) in I.items():
    for n in NAMES.get(k,'').split(): open(f'{D}/scalable/apps/{n}.svg','w').write(tile(bg,g))
for k,ns in(('trash','user-trash'),('trashfull','user-trash-full')): open(f'{D}/scalable/places/{ns}.svg','w').write(tile(*I[k]))
# folders
E={'documents':'M6 2.500h8V8h5v13.500H6zM15.500 3l3.500 3.500h-3.500z','pictures':'M3 5h18v14H3zm3 11.500h12.500l-4-6-3.500 4.500-2-2.200zM8 8a1.600 1.600 0 1 0 0 3.200A1.600 1.600 0 0 0 8 8z','music':'M9 5l11-2.500V16a3 2.600 0 1 1-2-2.400V7L11 8.600V18.500a3 2.600 0 1 1-2-2.400z','videos':'M3 6h12v12H3zM16.500 10.500L21 7.500v9l-4.500-3z','download':'M10.500 3h3v8H18l-6 6-6-6h4.500zM5 19h14v2.200H5z','home':'M12 3l9 8h-2.500v9h-4.500v-6h-4v6H5.500v-9H3z','templates':'M4 4h16v4H4zM4 10h7v10H4zM13 10h7v10h-7z','publicshare':'M8.500 5a3.500 3.500 0 1 0 0 7 3.500 3.500 0 0 0 0-7zM2 19c0-3.500 3-5.500 6.500-5.500S15 15.500 15 19zM16 7a3 3 0 1 0 0 6 3 3 0 0 0 0-6zM16.500 19H22c0-2.800-2-4.500-5-4.800 1 1.200 1.500 2.800 1.500 4.800z','desktop':'M3 4h18v12H3zM8 18h8v2H8z','remote':'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zm-1 2.500V11H5.200A7 7 0 0 1 11 5.500zM13 5.500a7 7 0 0 1 5.800 5.500H13zM5.200 13H11v5.500A7 7 0 0 1 5.200 13zM13 18.500V13h5.800a7 7 0 0 1-5.800 5.500z','git':'M8.500 6.500L3 12l5.500 5.500 1.500-1.500-4-4 4-4zM15.500 6.500L21 12l-5.500 5.500L14 16l4-4-4-4z'}
def folder(e=None):
    em=f'<g transform="translate(22.700 30) scale(.78)" fill="#f3c39c" fill-opacity=".9"><path fill-rule="evenodd" d="{E[e]}"/></g>' if e else ''
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>{DEFS}</defs><g filter="url(#sh)"><path d="M5.500 15a4.500 4.500 0 0 1 4.500-4.500h14l6 6h24a4.500 4.500 0 0 1 4.500 4.500v14h-53z" fill="{O}"/><rect x="9.500" y="19" width="45" height="17" rx="2.500" fill="#fff4e6"/><path d="M5.500 24h53a3 3 0 0 1 3 3.400l-2.400 22a4.500 4.500 0 0 1-4.500 4.100H9.400a4.500 4.500 0 0 1-4.500-4.100l-2.400-22A3 3 0 0 1 5.500 24z" fill="url(#teal)"/></g><path d="M5.500 24.500h53" stroke="#fff" stroke-opacity=".5" stroke-width=".9"/>{em}</svg>'
P={None:'folder folder-open inode-directory folder-new folder-drag-accept folder-visiting folder-saved-search folder-recent','documents':'folder-documents','pictures':'folder-pictures folder-image','music':'folder-music folder-sound','videos':'folder-videos folder-video','download':'folder-download folder-downloads','home':'user-home folder-home','templates':'folder-templates','publicshare':'folder-publicshare folder-public','desktop':'user-desktop folder-desktop','remote':'folder-remote network-workgroup','git':'folder-git folder-development folder-code'}
for e,ns in P.items():
    for n in ns.split(): open(f'{D}/scalable/places/{n}.svg','w').write(folder(e))
shutil.copy(f'{D}/scalable/places/folder.svg',f'{D}/scalable/mimetypes/inode-directory.svg')
shutil.copy(f'{D}/scalable/places/folder.svg',f'{D}/small/mimetypes/inode-directory.svg')
# ---- file icons: one page shape, a colour per family; a plainer drawing below 31 px ----
def ink(d,c,w=3): return S(d,c,w)
def mpage(bg,edge,fold,g,small=False,k=1.22):
    if small and bg=='mdark': bg,fold='mdark2','#8fd3b6'      # tiny dark pages would sink into the window
    P='M17 5h21.500L53 19.500V53a6 6 0 0 1-6 6H17a6 6 0 0 1-6-6V11a6 6 0 0 1 6-6z'; X='M38.500 5L53 19.500H43.500a5 5 0 0 1-5-5z'
    s=f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><defs>{DEFS}{MDEFS}</defs>'
    if small: return s+F(P,f'url(#{bg})')+F(X,fold)+f'<g transform="translate(32 38) scale({k}) translate(-32 -38)">{g}</g></svg>'
    return s+f'<g filter="url(#sh)">{F(P,f"url(#{bg})")}</g>'+F(P,'url(#sheen)')+f'<path d="{P}" fill="none" stroke="{edge}" stroke-opacity=".55"/>'+F(X,fold)+g+'</svg>'
MDEFS=(lg('mcream',(0,'#fffaf2'),(1,'#e9d9c5'))+lg('mdark',(0,'#1e3e41'),(1,'#0b2021'))+lg('mdark2',(0,'#386c71'),(1,'#184144'))+lg('mrose',(0,'#f4b3b6'),(1,'#b9596c'))+lg('mcop',(0,'#f0bd94'),(1,'#b06a42'))+lg('mjade',(0,'#9fdccb'),(1,'#366d71'))+lg('mplum',(0,'#7d5a7c'),(1,'#35294a'))+lg('msky',(0,'#f3c9b4'),(1,'#c9767f'))
+'<linearGradient id="sheen" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff" stop-opacity=".22"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></linearGradient>')
T1,K1,R1,W1='#225a5f','#c07a4f','#c25f6d','#fff6ea'
BG={'cream':('mcream','#c9a988','#d9b592'),'dark':('mdark','#54858a','#3b696e'),'rose':('mrose','#ffd9d6','#fbd3cf'),'cop':('mcop','#ffe0c4','#fbdcc0'),'jade':('mjade','#d6f5ea','#cdf0e4'),'plum':('mplum','#c9a3c0','#b08aac')}
lines=lambda c,ys=(30,37,44),e=(45,45,37): ''.join(ink(f'M20 {y}H{x}',c,2.8) for y,x in zip(ys,e))
petal2=lambda a,L,w,c,o=1: f'<path transform="translate(32 49) rotate({a})" d="M0 0C{w} {-L*.3} {w*.9} {-L*.72} 0 {-L}C{-w*.9} {-L*.72} {-w} {-L*.3} 0 0Z" fill="{c}" fill-opacity="{o}"/>'
M={
'unknown':('cream',''.join(petal2(a,L,5.5,c,o) for a,L,c,o in((-58,16,'#c98a62',.55),(58,16,'#c98a62',.55),(-28,20,R1,.55),(28,20,R1,.55),(0,23,R1,.8)))),
'text':('cream',lines('#5e7e80')),
'document':('cream',ink('M20 27H34',R1,3.6)+lines(T1,(35,42,49),(45,45,38))),
'pdf':('rose',ink('M17.500 45V32h4.200a4 4 0 0 1 0 8H17.500M28.700 32v13h3a6.500 6.500 0 0 0 0-13zM49 32h-7.500V45M41.500 38.500H47',W1,3)),
'sheet':('jade',f'<rect x="18.500" y="27" width="27" height="22" rx="3.500" fill="{W1}"/>'+f'<path d="M18.500 30.500a3.500 3.500 0 0 1 3.500-3.500h20a3.500 3.500 0 0 1 3.500 3.500v3.500h-27z" fill="#19464b"/>'+ink('M27.500 35v13.500M36.500 35v13.500M19.500 41.500h25','#5a949a',1.8)),
'slides':('cop',f'<rect x="17.500" y="26" width="29" height="19" rx="3" fill="{W1}"/>'+ink('M24 40.500v-4M30 40.500v-8M36 40.500v-6M41 40.500v-9.500',K1,2.8)+ink('M32 45.500v5M26.500 51h11',W1,2.6)),
'image':('jade',f'<rect x="17" y="25" width="30" height="24" rx="4" fill="{W1}"/><circle cx="39.500" cy="32" r="3.200" fill="{K1}"/>'+F('M19 46.500l8.500-11 6.500 8 4-4.500 7 7.500a2 2 0 0 1-1.500.700H20.500a1.800 1.800 0 0 1-1.500-.7z',T1)),
'audio':('rose',ink('M26.500 45.500V29.500l15-3.500v16',W1,3.2)+f'<circle cx="23" cy="45.500" r="4.300" fill="{W1}"/><circle cx="38" cy="42" r="4.300" fill="{W1}"/>'),
'video':('plum',f'<circle cx="32" cy="38" r="13" fill="{W1}" fill-opacity=".16"/>'+f'<path d="M28 31.500v13l11-6.500z" fill="{W1}" stroke="{W1}" stroke-width="2.500" stroke-linejoin="round"/>'),
'archive':('cop',''.join(f'<rect x="{x}" y="{y}" width="5" height="3.600" rx="1" fill="{W1}"/>' for x,y in((26.500,7),(31.500,12),(26.500,17),(31.500,22),(26.500,27)))+f'<path d="M28.500 33.500h7l2 11.500a4 4 0 0 1-4 4h-3a4 4 0 0 1-4-4z" fill="{W1}"/><rect x="30" y="41.500" width="4" height="4.500" rx="1.500" fill="{K1}"/>'),
'code':('dark',ink('M25 31l-7 7 7 7M39 31l7 7-7 7','#f3c39c',3.2)+ink('M34.300 29l-4.600 18','#8fd3b6',2.8)),
'data':('dark',ink('M27 28c-4 0-5 1.500-5 4.500S21 37 18.500 38c2.500 1 3.500 2.500 3.500 5.500s1 4.500 5 4.500M37 28c4 0 5 1.500 5 4.500S43 37 45.500 38c-2.500 1-3.500 2.500-3.500 5.500s-1 4.500-5 4.500','#f3c39c',3)+''.join(f'<circle cx="{x}" cy="38" r="1.700" fill="#8fd3b6"/>' for x in(28,32,36))),
'script':('dark',ink('M20 31l7 7-7 7','#8fd3b6',3.4)+ink('M32 46h12','#f3c39c',3.4)),
'web':('cream',f'<circle cx="32" cy="38" r="12.500" fill="{T1}"/>'+ink('M19.500 38h25M32 25.500c-7.500 7-7.500 18 0 25M32 25.500c7.500 7 7.500 18 0 25',W1,1.8)),
'exec':('dark',f'<rect x="21" y="27" width="22" height="22" rx="6" fill="#f3c39c" transform="rotate(45 32 38)"/>'+F('M29 32.500v11l9-5.500z','#19464b')),
'package':('cop',F('M32 26l13 6v13.500l-13 6-13-6V32z',W1)+ink('M19.800 32.500L32 38l12.200-5.500M32 38v12.500M25.500 29.200l12.300 5.600',K1,2)),
'disc':('dark',f'<circle cx="32" cy="38" r="13" fill="#a6e3d2"/><path d="M32 38L41 28.600A13 13 0 0 1 45 38z" fill="#fff" fill-opacity=".55"/><circle cx="32" cy="38" r="4.600" fill="#102b2d"/><circle cx="32" cy="38" r="1.700" fill="#f3c39c"/>'),
'torrent':('jade',ink('M32 26v15M25.500 35l6.500 6.500 6.500-6.500',W1,3.4)+ink('M20.500 43v3a3 3 0 0 0 3 3h17a3 3 0 0 0 3-3v-3',W1,3.2)),
'font':('cream',ink('M18.500 48l7.500-21 7.500 21M21 41.500h10',T1,3.2)+f'<circle cx="41" cy="43.500" r="4.400" fill="none" stroke="{K1}" stroke-width="3"/>'+ink('M45.500 38.500V48',K1,3)),
'book':('plum',F('M32 30c-4-3-9-3.500-14-3v20c5-.500 10 0 14 3z',W1)+F('M32 30c4-3 9-3.500 14-3v20c-5-.500-10 0-14 3z','#f1d9cd')+ink('M22 33.500c2.300 0 4.300.300 6 1M22 39c2.300 0 4.300.300 6 1',R1,1.8)),
'calendar':('cream',f'<rect x="19" y="27" width="26" height="22" rx="4" fill="{T1}"/><path d="M19 31a4 4 0 0 1 4-4h18a4 4 0 0 1 4 4v3H19z" fill="{R1}"/>'+''.join(f'<circle cx="{x}" cy="{y}" r="1.700" fill="{W1}"/>' for y in(39,44.500) for x in(25.500,32,38.500))),
'contact':('cream',f'<circle cx="32" cy="32.500" r="5.500" fill="{K1}"/>'+F('M20.500 49c0-6.500 5-9.500 11.500-9.500S43.500 42.500 43.500 49a1.500 1.500 0 0 1-1.500 1.500H22a1.500 1.500 0 0 1-1.500-1.500z',T1)),
'mail':('jade',f'<rect x="17.500" y="28" width="29" height="20" rx="4" fill="{W1}"/>'+ink('M20 31.500l12 9 12-9',R1,2.4)),
'key':('dark',f'<circle cx="26" cy="38" r="6.500" fill="none" stroke="#f3c39c" stroke-width="3.600"/>'+ink('M33 38h13M41 38v5.500M46 38v4','#f3c39c',3.4)),
'database':('dark',F('M20 30.500v15c0 2.500 5.400 4.500 12 4.500s12-2 12-4.500v-15z','#8fd3b6')+'<ellipse cx="32" cy="30.500" rx="12" ry="4.500" fill="#d3f3e8"/>'+ink('M20 38c0 2.500 5.400 4.500 12 4.500S44 40.500 44 38','#19464b',2)),
'markdown':('cream',ink('M18.500 46V31l6.500 8 6.500-8v15',T1,3.2)+ink('M41 31v14M36.800 41l4.200 4.500 4.200-4.500',K1,3)),
'model':('plum',ink('M32 26l11.500 6v12.500L32 50.500l-11.500-6V32zM20.500 32L32 38l11.500-6M32 38v12.500',W1,2.6)),
}
MN={
'unknown':'unknown application-octet-stream application-x-generic none gnome-fs-regular',
'text':'text-x-generic text-plain text-x-log text-x-readme text-x-changelog text-x-copying text-x-authors text-x-install application-x-subrip text-vtt text-x-ssa text-x-generic-template text-richtext',
'document':'x-office-document x-office-document-template application-msword application-rtf text-rtf application-vnd.openxmlformats-officedocument.wordprocessingml.document application-vnd.openxmlformats-officedocument.wordprocessingml.template application-vnd.oasis.opendocument.text application-vnd.oasis.opendocument.text-template application-x-abiword application-wps-office.docx application-wps-office.doc application-postscript application-vnd.ms-word application-vnd.apple.pages text-x-tex',
'pdf':'application-pdf gnome-mime-application-pdf application-x-pdf image-pdf application-x-bzpdf application-x-gzpdf',
'sheet':'x-office-spreadsheet x-office-spreadsheet-template text-csv text-tab-separated-values text-spreadsheet application-vnd.ms-excel application-vnd.openxmlformats-officedocument.spreadsheetml.sheet application-vnd.oasis.opendocument.spreadsheet application-wps-office.xlsx application-wps-office.xls application-x-gnumeric application-vnd.apple.numbers',
'slides':'x-office-presentation x-office-presentation-template application-vnd.ms-powerpoint application-vnd.openxmlformats-officedocument.presentationml.presentation application-vnd.oasis.opendocument.presentation application-wps-office.pptx application-vnd.apple.keynote',
'image':'image-x-generic x-office-drawing image-jpeg image-png image-gif image-webp image-jxl image-avif image-heif image-bmp image-tiff image-svg+xml image-svg+xml-compressed image-x-xcf image-vnd.adobe.photoshop image-x-icon image-vnd.microsoft.icon application-vnd.oasis.opendocument.graphics',
'audio':'audio-x-generic audio-mpeg audio-flac audio-ogg audio-mp4 audio-x-wav audio-x-matroska audio-aac audio-x-mpegurl audio-x-scpls audio-x-opus+ogg audio-vnd.wave audio-midi',
'video':'video-x-generic video-mp4 video-x-matroska video-webm video-quicktime video-x-msvideo video-mpeg video-mp2t video-ogg application-x-matroska',
'archive':'package-x-generic application-zip application-x-zip application-x-compressed-tar application-x-tar application-x-xz-compressed-tar application-x-bzip-compressed-tar application-x-bzip2-compressed-tar application-x-zstd-compressed-tar application-x-7z-compressed application-x-rar application-vnd.rar application-gzip application-x-xz application-x-bzip application-x-bzip2 application-zstd application-x-archive application-x-compress application-x-cpio application-x-lzma application-x-lz4 application-x-compressed',
'code':'text-x-script text-x-python text-x-python3 application-x-python-bytecode application-javascript text-javascript application-x-javascript text-x-typescript application-typescript text-jsx text-tsx text-x-csrc text-x-chdr text-x-c++src text-x-c++hdr text-x-c text-x-c++ text-x-csharp text-x-java text-x-java-source text-x-go text-rust text-x-rust text-x-ruby application-x-ruby application-x-php text-x-php text-css text-x-scss text-x-sass text-x-lua text-x-kotlin text-x-scala text-x-swift text-x-perl application-x-perl text-x-vala text-x-haskell text-x-r text-x-patch text-x-diff text-x-qml text-x-makefile text-x-cmake application-x-ipynb+json text-x-dart text-x-genie application-x-java text-x-elixir',
'data':'application-json application-x-json application-ld+json application-schema+json text-xml application-xml application-x-yaml application-yaml text-x-yaml application-toml text-x-toml application-x-desktop-config text-x-ini application-geo+json text-x-dtd application-xslt+xml application-rss+xml application-atom+xml',
'script':'application-x-shellscript text-x-sh text-x-shellscript application-x-csh application-x-fish application-x-bat application-x-msdos-program text-x-bash application-x-powershell application-x-awk',
'web':'text-html application-xhtml+xml application-x-mswinurl application-x-mimearchive application-vnd.ms-htmlhelp message-news text-x-uri',
'exec':'application-x-executable application-x-pie-executable application-x-sharedlib application-x-object application-x-ms-dos-executable application-x-msdownload application-vnd.microsoft.portable-executable application-x-dosexec application-vnd.appimage application-x-iso9660-appimage application-x-desktop application-x-core application-wasm application-x-elf',
'package':'application-x-deb application-vnd.debian.binary-package application-x-debian-package application-x-rpm application-x-xpinstall application-vnd.snap application-vnd.flatpak application-vnd.flatpak.ref application-x-java-archive application-java-archive application-vnd.android.package-archive application-x-msi application-x-chrome-extension application-x-ruby-gem application-x-pak application-x-addon',
'disc':'application-x-cd-image application-x-iso9660-image application-vnd.efi.iso application-vnd.efi.img application-x-raw-disk-image application-x-cue application-x-apple-diskimage application-x-virtualbox-vdi application-x-virtualbox-vmdk application-x-qemu-disk application-x-raw-disk-image-xz-compressed',
'torrent':'application-x-bittorrent application-x-partial-download',
'font':'font-x-generic font-ttf font-otf font-woff font-woff2 font-collection application-x-font-ttf application-x-font-otf application-x-font-type1 application-font-woff application-x-font-pcf',
'book':'application-epub+zip application-x-mobipocket-ebook application-vnd.amazon.mobi8-ebook application-vnd.comicbook+zip application-vnd.comicbook-rar application-x-cbz application-x-cbr application-x-cb7 application-x-cbt image-vnd.djvu image-vnd.djvu+multipage application-x-fictionbook+xml',
'calendar':'x-office-calendar text-calendar application-ics',
'contact':'x-office-address-book text-vcard text-x-vcard text-directory',
'mail':'message-rfc822 application-mbox application-vnd.ms-outlook message message-partial',
'key':'application-certificate application-pgp-keys application-pgp-encrypted application-pgp-signature application-x-x509-ca-cert application-x-pem-key application-pkcs12 application-x-pkcs12 application-pkcs8 application-pkix-cert application-x-keepass2 application-x-gnome-keyring application-vnd.openssh-key',
'database':'application-vnd.sqlite3 application-x-sqlite3 application-x-sqlite2 application-sql text-x-sql application-vnd.oasis.opendocument.database application-vnd.oasis.opendocument.base application-vnd.ms-access application-x-dbf application-vnd.apache.parquet',
'markdown':'text-markdown text-x-markdown text-x-web-markdown text-asciidoc text-x-rst',
'model':'model-x-generic model-stl model-obj model-gltf-binary model-gltf+json application-x-blender model-step model-3mf',
}
for k,(bg,g) in M.items():
    b,e,x=BG[bg]
    for d,small in(('scalable',False),('small',True)):
        t=mpage(b,e,x,g,small,1 if k=='archive' else 1.22)
        for n in MN[k].split(): open(f'{D}/{d}/mimetypes/{n}.svg','w').write(t)
# lotus emblem
def petal(a,L,w,f): return f'<path transform="translate(32 50) rotate({a})" d="M0 0C{w} {-L*.3} {w*.9} {-L*.72} 0 {-L}C{-w*.9} {-L*.72} {-w} {-L*.3} 0 0Z" fill="url(#{f})" stroke="#ffe3cf" stroke-width=".7"/>'
lotus=f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 5 64 50"><defs>{DEFS}</defs>'+''.join(petal(*p) for p in((-72,29,8,'cop'),(72,29,8,'cop'),(-44,34,9,'rose'),(44,34,9,'rose'),(-20,37,9,'rose'),(20,37,9,'rose'),(0,40,9.5,'cream')))+'</svg>'
open(f'{D}/scalable/apps/sarovar-lotus.svg','w').write(lotus)
# apps whose icon is a fixed file path: local launcher copies that use the theme's icon
A=H+'/.local/share/applications'; os.makedirs(A,exist_ok=True); made=[]
OV={'/var/lib/snapd/desktop/applications/'+a:b for a,b in{'firefox_firefox.desktop':'firefox','code_code.desktop':'code','discord_discord.desktop':'discord','postman_postman.desktop':'postman','simplenote_simplenote.desktop':'simplenote','superproductivity_superproductivity.desktop':'superproductivity','telegram-desktop_telegram-desktop.desktop':'telegram','thunderbird_thunderbird.desktop':'thunderbird','snap-store_snap-store.desktop':'snap-store','firmware-updater_firmware-updater.desktop':'firmware','desktop-security-center_desktop-security-center.desktop':'security'}.items()}
OV['/usr/share/applications/slack.desktop']='slack'
for src,n in OV.items():
    dst=A+'/'+os.path.basename(src)
    if os.path.exists(src) and (not os.path.exists(dst) or 'X-Sarovar=1' in open(dst).read()):
        t=re.sub(r'(?m)^Icon=/.*$',f'Icon=sarovar-{n}\nX-Sarovar=1',open(src).read(),count=1); open(dst,'w').write(t); made.append(dst)
print(len(os.listdir(D+'/scalable/apps')),'app icons;',len(made),'launchers')
